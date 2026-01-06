"""
用户自定义后处理函数模板
"""
from pathlib import Path
from typing import Dict, Any
import re


def process_markdown(markdown_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    用户自定义的Markdown后处理函数
    
    这是一个模板函数，用户可以根据需要修改此函数来实现自定义的后处理逻辑。
    
    Args:
        markdown_path: Markdown文件路径
        metadata: 元数据字典，包含：
            - pdf_path: 原始PDF路径
            - device_id: 使用的GPU设备ID
            - task_id: 任务ID
            - created_at: 任务创建时间
    
    Returns:
        处理结果字典，可以包含任意自定义信息
    """
    # 读取Markdown文件
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # ========== 在这里实现你的自定义处理逻辑 ==========
    
    # 示例1: 清理多余的空行
    processed_content = re.sub(r'\n{3,}', '\n\n', content)
    
    # 示例2: 添加文件头信息
    header = f"<!--\n"
    header += f"源PDF: {metadata.get('pdf_path', 'N/A')}\n"
    header += f"处理设备: {metadata.get('device_id', 'N/A')}\n"
    header += f"任务ID: {metadata.get('task_id', 'N/A')}\n"
    header += f"-->\n\n"
    processed_content = header + processed_content
    
    # 示例3: 其他自定义处理...
    # processed_content = your_custom_logic(processed_content)
    
    # ================================================
    
    # 保存处理后的文件
    with open(markdown_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    # 返回处理结果
    return {
        "processed": True,
        "output_path": markdown_path,
        "stats": {
            "lines": len(processed_content.split('\n')),
            "chars": len(processed_content),
            "original_lines": len(content.split('\n')),
            "original_chars": len(content)
        }
    }


# 异步版本示例（可选）
# import asyncio
# 
# async def process_markdown_async(markdown_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
#     """
#     异步版本的后处理函数
#     如果处理逻辑涉及IO操作，可以使用异步版本提高性能
#     """
#     async with aiofiles.open(markdown_path, 'r', encoding='utf-8') as f:
#         content = await f.read()
#     
#     # 处理逻辑...
#     processed_content = content  # 你的处理逻辑
#     
#     async with aiofiles.open(markdown_path, 'w', encoding='utf-8') as f:
#         await f.write(processed_content)
#     
#     return {"processed": True}

