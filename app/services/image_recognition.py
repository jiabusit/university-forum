"""
图片识别服务
支持多种OCR服务
"""

import base64
import json
import requests
from typing import Optional

class ImageRecognizer:
    """图片识别基类"""
    
    def recognize(self, image_data: bytes) -> str:
        """识别图片并返回文本"""
        raise NotImplementedError


class MinimaxRecognizer(ImageRecognizer):
    """Minimax 视觉模型识别"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "your-minimax-api-key"
        self.api_url = "https://api.minimax.chat/v1/chat/completions"
    
    def recognize(self, image_data: bytes) -> str:
        """使用 Minimax 视觉模型识别图片"""
        # 将图片转为 base64
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "MiniMax-VL",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": "请详细描述这张图片的内容"
                        }
                    ]
                }
            ]
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
            return "无法识别图片内容"
        except Exception as e:
            return f"识别失败: {str(e)}"


class TesseractRecognizer(ImageRecognizer):
    """Tesseract OCR 识别（免费开源）"""
    
    def __init__(self, lang: str = 'chi_sim+eng'):
        self.lang = lang
    
    def recognize(self, image_data: bytes) -> str:
        """使用 Tesseract OCR 识别图片中的文字"""
        try:
            import pytesseract
            from PIL import Image
            import io
            
            # 将 bytes 转为 Image
            image = Image.open(io.BytesIO(image_data))
            
            # OCR 识别
            text = pytesseract.image_to_string(image, lang=self.lang)
            return text.strip() if text else "未识别到文字"
        except ImportError:
            return "请安装 pytesseract: pip install pytesseract pillow"
        except Exception as e:
            return f"OCR识别失败: {str(e)}"


class AliYunRecognizer(ImageRecognizer):
    """阿里云 OCR 识别"""
    
    def __init__(self, access_key_id: str = None, access_key_secret: str = None):
        self.access_key_id = access_key_id or "your-access-key-id"
        self.access_key_secret = access_key_secret or "your-access-key-secret"
    
    def recognize(self, image_data: bytes) -> str:
        """使用阿里云 OCR 识别"""
        import AliYunOcr20191107 as aliyunocr
        from alibabacloud_ocr20191107.client import Client
        from alibabacloud_tea_util import models as util_models
        
        try:
            # 配置阿里云客户端
            config = aliyunocr.Config(
                access_key_id=self.access_key_id,
                access_key_secret=self.access_key_secret,
                endpoint="ocr.cn-hangzhou.aliyuncs.com",
                region_id="cn-hangzhou"
            )
            client = Client(config)
            
            # 调用通用文字识别API
            request = aliyunocr.RecognizeGeneralImageRequest(
                image_base64_content=base64.b64encode(image_data).decode('utf-8'),
                util_models.UtilRuntimeOptions()
            )
            response = client.recognize_general_image(request)
            return response.body.data.text if response.body and response.body.data else "未识别到文字"
        except Exception as e:
            return f"阿里云OCR识别失败: {str(e)}"


def get_recognizer(provider: str = 'minimax', **kwargs) -> ImageRecognizer:
    """获取识别器实例
    
    Args:
        provider: 提供商 ('minimax', 'tesseract', 'aliyun')
        **kwargs: 其他参数
    """
    if provider == 'minimax':
        return MinimaxRecognizer(kwargs.get('api_key'))
    elif provider == 'tesseract':
        return TesseractRecognizer(kwargs.get('lang', 'chi_sim+eng'))
    elif provider == 'aliyun':
        return AliYunRecognizer(
            kwargs.get('access_key_id'),
            kwargs.get('access_key_secret')
        )
    else:
        raise ValueError(f"不支持的识别提供商: {provider}")


# 默认识别器
_default_recognizer = None

def init_default_recognizer(provider: str = 'minimax', **kwargs):
    """初始化默认识别器"""
    global _default_recognizer
    _default_recognizer = get_recognizer(provider, **kwargs)

def recognize_image(image_data: bytes) -> str:
    """识别图片（使用默认识别器）"""
    global _default_recognizer
    if _default_recognizer is None:
        # 默认使用 Minimax
        _default_recognizer = MinimaxRecognizer()
    return _default_recognizer.recognize(image_data)
