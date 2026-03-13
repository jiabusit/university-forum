"""
飞书/企业微信图片识别 MCP 服务
"""
from flask import Flask, request, jsonify
from image_recognition import recognize_image, init_default_recognizer
import os
import requests

app = Flask(__name__)

# 从环境变量加载配置
def load_config():
    provider = os.environ.get('IMAGE_RECOGNITION_PROVIDER', 'minimax')
    
    if provider == 'minimax':
        api_key = os.environ.get('MINIMAX_API_KEY')
        init_default_recognizer('minimax', api_key=api_key)
    elif provider == 'tesseract':
        init_default_recognizer('tesseract')
    elif provider == 'aliyun':
        init_default_recognizer('aliyun', 
            access_key_id=os.environ.get('ALIYUN_ACCESS_KEY_ID'),
            access_key_secret=os.environ.get('ALIYUN_ACCESS_KEY_SECRET'))

load_config()

@app.route('/recognize', methods=['POST'])
def recognize():
    """识别图片接口"""
    if 'image' in request.files:
        # 文件上传
        image_data = request.files['image'].read()
    elif request.json and 'image_url' in request.json:
        # 图片URL
        try:
            response = requests.get(request.json['image_url'], timeout=30)
            image_data = response.content
        except Exception as e:
            return jsonify({'error': f'下载图片失败: {str(e)}'}), 400
    elif request.json and 'image_base64' in request.json:
        # Base64 编码的图片
        import base64
        try:
            image_data = base64.b64decode(request.json['image_base64'])
        except Exception as e:
            return jsonify({'error': f'解码失败: {str(e)}'}), 400
    else:
        return jsonify({'error': '请提供图片文件、URL或Base64'}), 400
    
    # 识别
    result = recognize_image(image_data)
    return jsonify({'result': result})


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port)
