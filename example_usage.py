"""
使用示例 - 展示如何编程式使用PDF处理系统
"""
import asyncio
from pathlib import Path
from gpu_manager import GPUManger
from async_processor import AsyncPDFProcessor
from post_processor import PostProcessor


async def example_basic_usage():
    """基础使用示例"""
    print("=" * 60)
    print("示例1: 基础使用")
    print("=" * 60)
    
    # 1. 初始化GPU管理器
    gpu_manager = GPUManger(
        devices=["cuda:0"],  # 使用单个GPU
        max_concurrent_tasks=2  # 每个GPU最多2个并发任务
    )
    
    # 2. 初始化后处理器（可选）
    post_processor = PostProcessor(
        module_path="post_processing.custom_processor",
        function_name="process_markdown"
    )
    
    # 3. 初始化PDF处理器
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config={
            "model_path": None,
            "batch_size": 1,
            "timeout": 3600
        },
        post_processor=post_processor,
        input_dir="./input_pdfs",
        output_dir="./output_markdowns"
    )
    
    # 4. 添加PDF文件
    # 方式1: 添加单个文件
    # await processor.add_pdf("path/to/file.pdf")
    
    # 方式2: 从目录批量添加
    task_ids = await processor.add_pdfs_from_directory("./input_pdfs")
    print(f"添加了 {len(task_ids)} 个处理任务")
    
    # 5. 启动工作协程
    workers = await processor.start_workers()
    
    # 6. 等待所有任务完成
    await processor.wait_all_complete()
    
    # 7. 获取统计信息
    stats = processor.get_stats()
    print(f"\n处理完成！统计信息:")
    print(f"  总计: {stats['total']}")
    print(f"  成功: {stats['processed']}")
    print(f"  失败: {stats['failed']}")


async def example_multi_gpu():
    """多GPU使用示例"""
    print("=" * 60)
    print("示例2: 多GPU并行处理")
    print("=" * 60)
    
    # 配置多个GPU
    gpu_manager = GPUManger(
        devices=["cuda:0", "cuda:1", "cuda:2"],  # 3个GPU
        max_concurrent_tasks=2  # 每个GPU最多2个并发任务 = 总共6个并发任务
    )
    
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config={"model_path": None, "batch_size": 1, "timeout": 3600}
    )
    
    # 添加大量PDF文件
    await processor.add_pdfs_from_directory("./input_pdfs")
    
    # 启动工作协程（会自动根据GPU数量调整）
    workers = await processor.start_workers()
    
    # 定期打印进度
    async def monitor_progress():
        while True:
            await asyncio.sleep(5)
            stats = processor.get_stats()
            print(f"进度: {stats['processed']}/{stats['total']} "
                  f"(处理中: {stats['processing']}, 队列: {stats['queue_size']})")
            if stats['queue_size'] == 0 and stats['processing'] == 0:
                break
    
    monitor_task = asyncio.create_task(monitor_progress())
    await processor.wait_all_complete()
    monitor_task.cancel()
    
    print("\n所有任务完成！")


async def example_custom_post_processing():
    """自定义后处理示例"""
    print("=" * 60)
    print("示例3: 自定义后处理")
    print("=" * 60)
    
    # 使用自定义的后处理模块
    post_processor = PostProcessor(
        module_path="post_processing.custom_processor",  # 你的自定义模块
        function_name="process_markdown"  # 你的自定义函数名
    )
    
    gpu_manager = GPUManger(devices=["cuda:0"], max_concurrent_tasks=1)
    
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config={"model_path": None, "batch_size": 1, "timeout": 3600},
        post_processor=post_processor  # 启用后处理
    )
    
    await processor.add_pdfs_from_directory("./input_pdfs")
    workers = await processor.start_workers()
    await processor.wait_all_complete()
    
    print("处理完成（包含后处理）！")


async def example_single_file():
    """单文件处理示例"""
    print("=" * 60)
    print("示例4: 处理单个PDF文件")
    print("=" * 60)
    
    gpu_manager = GPUManger(devices=["cuda:0"], max_concurrent_tasks=1)
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config={"model_path": None, "batch_size": 1, "timeout": 3600}
    )
    
    # 处理单个文件
    pdf_path = "./input_pdfs/example.pdf"
    output_path = "./output_markdowns/example.md"
    
    if Path(pdf_path).exists():
        task_id = await processor.add_pdf(pdf_path, output_path)
        print(f"添加任务: {task_id}")
        
        workers = await processor.start_workers()
        await processor.wait_all_complete()
        
        print(f"处理完成: {pdf_path} -> {output_path}")
    else:
        print(f"文件不存在: {pdf_path}")


if __name__ == "__main__":
    # 运行示例（取消注释你想要运行的示例）
    
    # asyncio.run(example_basic_usage())
    # asyncio.run(example_multi_gpu())
    # asyncio.run(example_custom_post_processing())
    # asyncio.run(example_single_file())
    
    print("请取消注释上面的示例函数来运行")

