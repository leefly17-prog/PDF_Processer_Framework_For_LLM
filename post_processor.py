"""
后处理器模板 - 提供后处理框架，具体逻辑由用户函数实现
"""
import asyncio
import importlib
from pathlib import Path
from typing import Callable, Optional, Dict, Any
from loguru import logger


class PostProcessor:
    """Markdown后处理器"""
    
    def __init__(self, module_path: str, function_name: str = "process_markdown"):
        """
        初始化后处理器
        
        Args:
            module_path: 用户自定义后处理函数的模块路径，如 "post_processing.custom_processor"
            function_name: 后处理函数名称，默认为 "process_markdown"
        """
        self.module_path = module_path
        self.function_name = function_name
        self.process_func: Optional[Callable] = None
        
        # 加载用户自定义的后处理函数
        self._load_processor()
    
    def _load_processor(self):
        """加载用户自定义的后处理函数"""
        try:
            module = importlib.import_module(self.module_path)
            self.process_func = getattr(module, self.function_name, None)
            
            if self.process_func is None:
                logger.warning(
                    f"未找到后处理函数 '{self.function_name}' 在模块 '{self.module_path}'，"
                    f"将使用默认的空处理函数"
                )
                self.process_func = self._default_processor
            else:
                logger.info(f"成功加载后处理函数: {self.module_path}.{self.function_name}")
                
        except ImportError as e:
            logger.warning(
                f"无法导入后处理模块 '{self.module_path}': {str(e)}，"
                f"将使用默认的空处理函数"
            )
            self.process_func = self._default_processor
    
    async def process(self, markdown_path: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理Markdown文件
        
        Args:
            markdown_path: Markdown文件路径
            metadata: 可选的元数据字典，包含PDF路径、处理信息等
            
        Returns:
            处理结果字典
        """
        try:
            logger.info(f"开始后处理Markdown文件: {markdown_path}")
            
            # 检查文件是否存在
            if not Path(markdown_path).exists():
                logger.error(f"Markdown文件不存在: {markdown_path}")
                return {
                    "success": False,
                    "error": "文件不存在",
                    "markdown_path": markdown_path
                }
            
            # 准备元数据
            if metadata is None:
                metadata = {}
            
            # 调用用户自定义的处理函数
            # 如果函数是异步的，直接await；如果是同步的，使用to_thread
            if asyncio.iscoroutinefunction(self.process_func):
                result = await self.process_func(markdown_path, metadata)
            else:
                result = await asyncio.to_thread(self.process_func, markdown_path, metadata)
            
            logger.info(f"后处理完成: {markdown_path}")
            return {
                "success": True,
                "markdown_path": markdown_path,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"后处理异常: {markdown_path}, 错误: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "markdown_path": markdown_path
            }
    
    @staticmethod
    def _default_processor(markdown_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        默认的空处理函数（当用户未提供自定义函数时使用）
        
        Args:
            markdown_path: Markdown文件路径
            metadata: 元数据字典
            
        Returns:
            处理结果
        """
        logger.info(f"使用默认后处理函数处理: {markdown_path}")
        return {
            "processed": True,
            "message": "使用默认后处理函数（无实际操作）"
        }


# 用户自定义后处理函数模板
# 用户需要创建自己的后处理模块，实现类似以下签名的函数：

"""
# 示例：post_processing/custom_processor.py

from pathlib import Path
from typing import Dict, Any
import re

def process_markdown(markdown_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    '''
    用户自定义的Markdown后处理函数
    
    Args:
        markdown_path: Markdown文件路径
        metadata: 元数据字典，可能包含：
            - pdf_path: 原始PDF路径
            - device_id: 使用的GPU设备ID
            - processing_time: 处理时间等
    
    Returns:
        处理结果字典
    '''
    # 读取Markdown文件
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 执行自定义处理逻辑
    # 例如：清理格式、提取特定内容、添加元数据等
    processed_content = content  # 在这里实现你的处理逻辑
    
    # 保存处理后的文件（可选）
    output_path = markdown_path  # 或指定新路径
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    return {
        "processed": True,
        "output_path": output_path,
        "stats": {
            "lines": len(processed_content.split('\n')),
            "chars": len(processed_content)
        }
    }
"""

