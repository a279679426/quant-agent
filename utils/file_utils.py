import os
import json
import yaml
from typing import List, Dict, Tuple, Any
def load_config(file_path: str) -> List[Dict[str, Any]]:
    """加载回测配置文件，自动识别JSON/YAML格式并返回列表格式配置\n\n    Args:\n        file_path: 配置文件路径\n    Returns:\n        配置列表，格式为[{}, {}]\n    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.json':
        with open(file_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    elif ext in ('.yaml', '.yml'):
        with open(file_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
    else:
        raise ValueError(f"不支持的配置文件格式: {ext}，仅支持.json, .yaml, .yml")
    
    # 确保返回列表格式
    if not isinstance(config, list):
        return [config]
    return config
