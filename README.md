# PDF批量处理系统

一个基于异步框架的大规模PDF处理系统，使用MinerU将PDF转换为Markdown格式，支持多GPU并行处理和自定义后处理。

## 功能特性

- ✅ **异步处理框架**: 基于asyncio的高性能异步处理
- ✅ **多GPU支持**: 动态配置GPU资源，支持多GPU并行处理
- ✅ **生产者-消费者模式**: 自动任务队列管理，高效资源利用
- ✅ **MinerU集成**: 使用MinerU进行PDF到Markdown的转换
- ✅ **自定义后处理**: 模板化的后处理系统，支持用户自定义处理逻辑
- ✅ **灵活配置**: YAML配置文件，易于调整参数

## 项目结构

```
PDF_Processer_For_LLM/
├── main.py                 # 主入口程序
├── async_processor.py      # 异步处理框架（生产者-消费者）
├── gpu_manager.py          # GPU资源管理器
├── mineru_processor.py     # MinerU PDF处理器
├── post_processor.py       # 后处理器模板系统
├── config.yaml             # 配置文件
├── requirements.txt        # 依赖包
├── post_processing/        # 后处理模块
│   ├── __init__.py
│   └── custom_processor.py # 用户自定义后处理函数模板
├── input_pdfs/             # 输入PDF目录（需创建）
├── output_markdowns/       # 输出Markdown目录（自动创建）
└── logs/                   # 日志目录（自动创建）
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置说明

编辑 `config.yaml` 文件来配置系统参数：

### GPU配置
```yaml
gpu:
  devices:
    - "cuda:0"
    - "cuda:1"
  max_concurrent_tasks: 2  # 每个GPU的最大并发任务数
```

### 路径配置
```yaml
paths:
  input_dir: "./input_pdfs"      # PDF输入目录
  output_dir: "./output_markdowns" # Markdown输出目录
  temp_dir: "./temp"              # 临时文件目录
```

### MinerU配置
```yaml
mineru:
  model_path: null  # MinerU模型路径（可选）
  batch_size: 1
  timeout: 3600     # 单个PDF处理超时时间（秒）
```

### 后处理配置
```yaml
post_processing:
  enabled: true
  module_path: "post_processing.custom_processor"  # 后处理模块路径
  function_name: "process_markdown"                 # 后处理函数名
```

## 使用方法

### 1. 准备PDF文件

将需要处理的PDF文件放入 `input_pdfs/` 目录（或配置文件中指定的输入目录）。

### 2. 配置GPU和后处理

根据你的硬件资源修改 `config.yaml`：
- 设置可用的GPU设备
- 调整每个GPU的并发任务数
- 配置后处理模块路径

### 3. 自定义后处理逻辑

编辑 `post_processing/custom_processor.py` 中的 `process_markdown` 函数，实现你的自定义后处理逻辑：

```python
def process_markdown(markdown_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    # 读取Markdown文件
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 实现你的自定义处理逻辑
    processed_content = your_custom_logic(content)
    
    # 保存处理后的文件
    with open(markdown_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    return {"processed": True, "stats": {...}}
```

### 4. 运行处理程序

```bash
python main.py
```

程序将：
1. 自动扫描输入目录中的所有PDF文件
2. 将任务加入处理队列
3. 使用配置的GPU资源并行处理
4. 对每个处理完成的Markdown文件执行后处理
5. 输出处理统计信息

## 集成MinerU

**重要**: 当前 `mineru_processor.py` 中的MinerU调用是占位符实现。你需要根据实际的MinerU API进行集成：

### 方法1: 使用MinerU Python API

如果MinerU提供Python API，修改 `mineru_processor.py` 中的 `_run_mineru` 方法：

```python
from mineru import MinerU

def _run_mineru(self, pdf_path: str, output_path: str) -> Dict[str, Any]:
    mineru = MinerU(device=self.device_id, model_path=self.model_path)
    result = mineru.convert_pdf_to_markdown(pdf_path, output_path)
    return {"success": True, "output_path": output_path}
```

### 方法2: 使用命令行调用

如果MinerU需要通过命令行调用：

```python
import subprocess

def _run_mineru(self, pdf_path: str, output_path: str) -> Dict[str, Any]:
    cmd = [
        "python", "-m", "mineru",
        "--input", pdf_path,
        "--output", output_path,
        "--device", self.device_id
    ]
    result = subprocess.run(
        cmd, 
        capture_output=True, 
        text=True, 
        timeout=self.timeout
    )
    if result.returncode == 0:
        return {"success": True, "output_path": output_path}
    else:
        return {"success": False, "error": result.stderr}
```

## 高级用法

### 编程式使用

你也可以在Python代码中直接使用：

```python
import asyncio
from gpu_manager import GPUManger
from async_processor import AsyncPDFProcessor
from post_processor import PostProcessor

async def custom_process():
    # 初始化GPU管理器
    gpu_manager = GPUManger(
        devices=["cuda:0", "cuda:1"],
        max_concurrent_tasks=2
    )
    
    # 初始化后处理器
    post_processor = PostProcessor(
        module_path="post_processing.custom_processor",
        function_name="process_markdown"
    )
    
    # 初始化处理器
    processor = AsyncPDFProcessor(
        gpu_manager=gpu_manager,
        mineru_config={"model_path": None, "batch_size": 1, "timeout": 3600},
        post_processor=post_processor
    )
    
    # 添加单个PDF
    await processor.add_pdf("path/to/file.pdf")
    
    # 或批量添加
    await processor.add_pdfs_from_directory("./input_pdfs")
    
    # 启动工作协程
    workers = await processor.start_workers()
    
    # 等待完成
    await processor.wait_all_complete()
    
    # 获取统计信息
    stats = processor.get_stats()
    print(stats)

asyncio.run(custom_process())
```

## 注意事项

1. **MinerU集成**: 需要根据实际的MinerU安装和API进行集成
2. **GPU资源**: 确保有足够的GPU内存来支持配置的并发任务数
3. **文件路径**: 确保输入目录存在且包含PDF文件
4. **后处理函数**: 后处理函数可以是同步或异步的，系统会自动适配

## 日志

程序运行时会输出详细的日志信息，包括：
- 任务添加和处理状态
- GPU资源使用情况
- 处理进度和统计信息
- 错误和警告信息

日志文件保存在 `logs/processor.log`（如果配置了日志文件路径）。

## 许可证

MIT License

