"""
GPU管理器 - 负责管理GPU资源分配和任务调度
"""
import asyncio
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from loguru import logger
import threading


@dataclass
class GPUDevice:
    """GPU设备信息"""
    device_id: str
    max_concurrent: int
    current_tasks: int = 0
    lock: threading.Lock = None
    
    def __post_init__(self):
        if self.lock is None:
            self.lock = threading.Lock()


class GPUManger:
    """GPU资源管理器"""
    
    def __init__(self, devices: List[str], max_concurrent_tasks: int = 2):
        """
        初始化GPU管理器
        
        Args:
            devices: GPU设备列表，如 ["cuda:0", "cuda:1"]
            max_concurrent_tasks: 每个GPU的最大并发任务数
        """
        self.devices: List[GPUDevice] = []
        self._semaphores: Dict[str, asyncio.Semaphore] = {}
        self._device_queue: asyncio.Queue = asyncio.Queue()
        
        # 初始化GPU设备
        for device_id in devices:
            gpu_device = GPUDevice(
                device_id=device_id,
                max_concurrent=max_concurrent_tasks
            )
            self.devices.append(gpu_device)
            self._semaphores[device_id] = asyncio.Semaphore(max_concurrent_tasks)
            # 将设备加入队列（使用put_nowait因为这是在同步的__init__中）
            for _ in range(max_concurrent_tasks):
                self._device_queue.put_nowait(device_id)
        
        logger.info(f"初始化GPU管理器: {len(devices)}个GPU设备，每个GPU最大并发数: {max_concurrent_tasks}")
    
    async def acquire_device(self) -> str:
        """
        获取一个可用的GPU设备
        
        Returns:
            GPU设备ID
        """
        device_id = await self._device_queue.get()
        logger.debug(f"获取GPU设备: {device_id}")
        return device_id
    
    async def release_device(self, device_id: str):
        """
        释放GPU设备
        
        Args:
            device_id: GPU设备ID
        """
        await self._device_queue.put(device_id)
        logger.debug(f"释放GPU设备: {device_id}")
    
    async def get_device_semaphore(self, device_id: str) -> asyncio.Semaphore:
        """
        获取设备的信号量
        
        Args:
            device_id: GPU设备ID
            
        Returns:
            信号量对象
        """
        return self._semaphores[device_id]
    
    def get_available_devices(self) -> List[str]:
        """
        获取所有可用设备ID列表
        
        Returns:
            设备ID列表
        """
        return [device.device_id for device in self.devices]
    
    def get_device_stats(self) -> Dict[str, Any]:
        """
        获取设备使用统计
        
        Returns:
            设备统计信息字典
        """
        stats = {}
        for device in self.devices:
            with device.lock:
                stats[device.device_id] = {
                    "max_concurrent": device.max_concurrent,
                    "current_tasks": device.current_tasks,
                    "available": device.max_concurrent - device.current_tasks
                }
        return stats

