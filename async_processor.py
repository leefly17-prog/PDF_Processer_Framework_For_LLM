"""
异步PDF处理框架 - 生产者-消费者模式
"""
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable
from loguru import logger
from dataclasses import dataclass
from datetime import datetime

from gpu_manager import GPUManger
from mineru_processor import MinerUProcessor
from post_processor import PostProcessor


@dataclass
class ProcessingTask:
    """处理任务"""
    pdf_path: str
    output_path: str
    task_id: str
    created_at: datetime


class AsyncPDFProcessor:
    """异步PDF处理器 - 生产者-消费者模式"""
    
    def __init__(
        self,
        gpu_manager: GPUManger,
        mineru_config: Dict[str, Any],
        post_processor: Optional[PostProcessor] = None,
        input_dir: str = "./input_pdfs",
        output_dir: str = "./output_markdowns"
    ):
        """
        初始化异步PDF处理器
        
        Args:
            gpu_manager: GPU管理器实例
            mineru_config: MinerU配置字典
            post_processor: 后处理器实例（可选）
            input_dir: 输入PDF目录
            output_dir: 输出Markdown目录
        """
        self.gpu_manager = gpu_manager
        self.mineru_config = mineru_config
        self.post_processor = post_processor
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        
        # 创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 任务队列
        self.task_queue: asyncio.Queue = asyncio.Queue()
        
        # 统计信息
        self.stats = {
            "total": 0,
            "processed": 0,
            "failed": 0,
            "processing": 0
        }
        
        logger.info("初始化异步PDF处理器")
    
    async def add_pdf(self, pdf_path: str, output_path: Optional[str] = None) -> str:
        """
        添加PDF文件到处理队列（生产者）
        
        Args:
            pdf_path: PDF文件路径
            output_path: 输出Markdown路径（可选，默认自动生成）
            
        Returns:
            任务ID
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        # 生成输出路径
        if output_path is None:
            output_path = self._generate_output_path(pdf_path)
        else:
            output_path = Path(output_path)
        
        # 创建任务
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        task = ProcessingTask(
            pdf_path=str(pdf_path.absolute()),
            output_path=str(output_path.absolute()),
            task_id=task_id,
            created_at=datetime.now()
        )
        
        # 添加到队列
        await self.task_queue.put(task)
        self.stats["total"] += 1
        
        logger.info(f"添加PDF任务到队列: {pdf_path} -> {output_path} (任务ID: {task_id})")
        return task_id
    
    async def add_pdfs_from_directory(self, directory: Optional[str] = None, 
                                     pattern: str = "*.pdf") -> List[str]:
        """
        从目录批量添加PDF文件
        
        Args:
            directory: PDF目录路径（可选，默认使用input_dir）
            pattern: 文件匹配模式，默认为 "*.pdf"
            
        Returns:
            任务ID列表
        """
        if directory is None:
            directory = self.input_dir
        else:
            directory = Path(directory)
        
        if not directory.exists():
            logger.warning(f"目录不存在: {directory}")
            return []
        
        # 查找所有PDF文件
        pdf_files = list(directory.glob(pattern))
        logger.info(f"在目录 {directory} 中找到 {len(pdf_files)} 个PDF文件")
        
        # 添加所有PDF到队列
        task_ids = []
        for pdf_file in pdf_files:
            try:
                task_id = await self.add_pdf(pdf_file)
                task_ids.append(task_id)
            except Exception as e:
                logger.error(f"添加PDF失败: {pdf_file}, 错误: {str(e)}")
        
        return task_ids
    
    def _generate_output_path(self, pdf_path: Path) -> Path:
        """
        根据PDF路径生成输出Markdown路径
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            输出Markdown路径
        """
        # 保持相对目录结构
        relative_path = pdf_path.relative_to(self.input_dir) if pdf_path.is_relative_to(self.input_dir) else pdf_path.name
        output_path = self.output_dir / relative_path.with_suffix('.md')
        return output_path
    
    async def _worker(self, worker_id: int):
        """
        工作协程（消费者）- 从队列中取出任务并处理
        
        Args:
            worker_id: 工作协程ID
        """
        logger.info(f"启动工作协程 {worker_id}")
        
        while True:
            try:
                # 从队列获取任务
                task = await self.task_queue.get()
                
                # 获取可用GPU设备
                device_id = await self.gpu_manager.acquire_device()
                
                try:
                    # 更新统计
                    self.stats["processing"] += 1
                    
                    logger.info(f"工作协程 {worker_id} 开始处理任务: {task.task_id} (设备: {device_id})")
                    
                    # 创建MinerU处理器
                    processor = MinerUProcessor(
                        device_id=device_id,
                        model_path=self.mineru_config.get("model_path"),
                        batch_size=self.mineru_config.get("batch_size", 1),
                        timeout=self.mineru_config.get("timeout", 3600)
                    )
                    
                    # 处理PDF
                    result = await processor.process_pdf(task.pdf_path, task.output_path)
                    
                    if result["success"]:
                        self.stats["processed"] += 1
                        logger.info(f"任务 {task.task_id} 处理成功")
                        
                        # 后处理
                        if self.post_processor:
                            post_result = await self.post_processor.process(
                                task.output_path,
                                metadata={
                                    "pdf_path": task.pdf_path,
                                    "device_id": device_id,
                                    "task_id": task.task_id,
                                    "created_at": task.created_at.isoformat()
                                }
                            )
                            if post_result["success"]:
                                logger.info(f"任务 {task.task_id} 后处理成功")
                            else:
                                logger.warning(f"任务 {task.task_id} 后处理失败: {post_result.get('error')}")
                    else:
                        self.stats["failed"] += 1
                        logger.error(f"任务 {task.task_id} 处理失败: {result.get('error')}")
                
                finally:
                    # 释放GPU设备
                    await self.gpu_manager.release_device(device_id)
                    self.stats["processing"] -= 1
                    self.task_queue.task_done()
                    
            except asyncio.CancelledError:
                logger.info(f"工作协程 {worker_id} 被取消")
                break
            except Exception as e:
                logger.error(f"工作协程 {worker_id} 发生异常: {str(e)}")
                if 'task' in locals():
                    self.stats["failed"] += 1
                    self.stats["processing"] -= 1
                    self.task_queue.task_done()
    
    async def start_workers(self, num_workers: Optional[int] = None):
        """
        启动工作协程
        
        Args:
            num_workers: 工作协程数量（可选，默认等于总GPU并发数）
        """
        if num_workers is None:
            # 默认工作协程数 = GPU数量 * 每个GPU的并发数
            devices = self.gpu_manager.get_available_devices()
            device_stats = self.gpu_manager.get_device_stats()
            num_workers = sum(stats["max_concurrent"] for stats in device_stats.values())
        
        logger.info(f"启动 {num_workers} 个工作协程")
        
        # 创建并启动工作协程
        workers = []
        for i in range(num_workers):
            worker = asyncio.create_task(self._worker(i))
            workers.append(worker)
        
        return workers
    
    async def wait_all_complete(self):
        """等待所有任务完成"""
        await self.task_queue.join()
        logger.info("所有任务已完成")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取处理统计信息"""
        return {
            **self.stats,
            "queue_size": self.task_queue.qsize(),
            "gpu_stats": self.gpu_manager.get_device_stats()
        }

