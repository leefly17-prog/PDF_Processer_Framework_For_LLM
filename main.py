"""
主入口 - PDF批量处理程序
"""
import asyncio
import yaml
from pathlib import Path
from loguru import logger
from typing import Optional

from gpu_manager import GPUManger
from async_processor import AsyncPDFProcessor
from post_processor import PostProcessor


def load_config(config_path: str = "config.yaml") -> dict:
    """
    加载配置文件
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        配置字典
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """
    设置日志
    
    Args:
        log_level: 日志级别
        log_file: 日志文件路径（可选）
    """
    logger.remove()  # 移除默认处理器
    
    # 控制台输出
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=log_level
    )
    
    # 文件输出（如果指定）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level=log_level,
            rotation="100 MB",
            retention="7 days"
        )


async def main():
    """主函数"""
    # 加载配置
    config = load_config("config.yaml")
    
    # 设置日志
    log_config = config.get("logging", {})
    setup_logging(
        log_level=log_config.get("level", "INFO"),
        log_file=log_config.get("log_file")
    )
    
    logger.info("=" * 60)
    logger.info("PDF批量处理程序启动")
    logger.info("=" * 60)
    
    # 初始化GPU管理器
    gpu_config = config.get("gpu", {})
    gpu_manager = GPUManger(
        devices=gpu_config.get("devices", ["cuda:0"]),
        max_concurrent_tasks=gpu_config.get("max_concurrent_tasks", 2)
    )
    
    # 初始化后处理器（如果启用）
    post_processor = None
    post_config = config.get("post_processing", {})
    if post_config.get("enabled", True):
        try:
            post_processor = PostProcessor(
                module_path=post_config.get("module_path", "post_processing.custom_processor"),
                function_name=post_config.get("function_name", "process_markdown")
            )
            logger.info("后处理器已启用")
        except Exception as e:
            logger.warning(f"后处理器初始化失败: {str(e)}，将跳过后处理步骤")
    
    # 初始化异步PDF处理器
    paths_config = config.get("paths", {})
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config=config.get("mineru", {}),
        post_processor=post_processor,
        input_dir=paths_config.get("input_dir", "./input_pdfs"),
        output_dir=paths_config.get("output_dir", "./output_markdowns")
    )
    
    # 从目录添加PDF文件
    logger.info("扫描并添加PDF文件...")
    task_ids = await processor.add_pdfs_from_directory()
    logger.info(f"共添加 {len(task_ids)} 个PDF处理任务")
    
    if len(task_ids) == 0:
        logger.warning("未找到任何PDF文件，程序退出")
        return
    
    # 启动工作协程
    workers = await processor.start_workers()
    
    # 定期打印统计信息
    async def print_stats():
        while True:
            await asyncio.sleep(10)  # 每10秒打印一次
            stats = processor.get_stats()
            logger.info(
                f"处理进度: 总计={stats['total']}, "
                f"已完成={stats['processed']}, "
                f"失败={stats['failed']}, "
                f"处理中={stats['processing']}, "
                f"队列剩余={stats['queue_size']}"
            )
    
    stats_task = asyncio.create_task(print_stats())
    
    try:
        # 等待所有任务完成
        await processor.wait_all_complete()
        
        # 取消统计任务
        stats_task.cancel()
        try:
            await stats_task
        except asyncio.CancelledError:
            pass
        
        # 取消所有工作协程
        for worker in workers:
            worker.cancel()
        
        # 等待工作协程结束
        await asyncio.gather(*workers, return_exceptions=True)
        
        # 打印最终统计
        final_stats = processor.get_stats()
        logger.info("=" * 60)
        logger.info("处理完成！最终统计:")
        logger.info(f"  总计: {final_stats['total']}")
        logger.info(f"  成功: {final_stats['processed']}")
        logger.info(f"  失败: {final_stats['failed']}")
        logger.info("=" * 60)
        
    except KeyboardInterrupt:
        logger.warning("收到中断信号，正在停止...")
        stats_task.cancel()
        for worker in workers:
            worker.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        logger.info("程序已停止")


if __name__ == "__main__":
    asyncio.run(main())

