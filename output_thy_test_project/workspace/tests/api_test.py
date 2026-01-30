import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_health_check():
    """测试健康检查"""
    print("=== 测试健康检查 ===")
    try:
        response = requests.get("http://localhost:8000/health")
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
        assert response.status_code == 200
        print("✓ 健康检查通过\n")
    except Exception as e:
        print(f"✗ 健康检查失败: {e}\n")

def test_send_message():
    """测试发送消息"""
    print("=== 测试发送消息 ===")
    try:
        payload = {
            "message": "你好，请介绍一下你自己",
            "use_rag": True,
            "use_graph": True,
            "collection_name": "default"
        }
        response = requests.post(f"{BASE_URL}/chat/send", json=payload)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"回答: {data.get('answer', 'N/A')[:100]}...")
            print(f"对话ID: {data.get('conversation_id', 'N/A')}")
            print("✓ 消息发送成功\n")
            return data.get('conversation_id')
        else:
            print(f"✗ 消息发送失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 消息发送失败: {e}\n")
    return None

def test_get_conversations():
    """测试获取对话列表"""
    print("=== 测试获取对话列表 ===")
    try:
        response = requests.get(f"{BASE_URL}/chat/conversations")
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"对话数量: {len(data.get('conversations', []))}")
            print("✓ 获取对话列表成功\n")
        else:
            print(f"✗ 获取对话列表失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 获取对话列表失败: {e}\n")

def test_upload_document():
    """测试上传文档"""
    print("=== 测试上传文档 ===")
    # 创建一个测试文件
    test_file = "test_document.txt"
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write("这是一个测试文档。\n" * 50)
        f.write("智能客服系统支持多种功能，包括文档问答、知识图谱查询等。\n" * 10)
        f.write("RAG技术结合向量检索和大语言模型，提供精准的答案。\n" * 10)
    
    try:
        with open(test_file, 'rb') as f:
            files = {'file': (test_file, f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/documents/upload", files=files)
        
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            doc_id = data.get('id')
            print(f"文档ID: {doc_id}")
            print(f"文件名: {data.get('filename', 'N/A')}")
            print("✓ 文档上传成功\n")
            return doc_id
        else:
            print(f"✗ 文档上传失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 文档上传失败: {e}\n")
    finally:
        import os
        if os.path.exists(test_file):
            os.remove(test_file)
    return None

def test_process_document(doc_id):
    """测试处理文档"""
    if not doc_id:
        print("=== 跳过文档处理测试（无有效文档ID） ===\n")
        return
    
    print("=== 测试处理文档 ===")
    try:
        payload = {
            "document_id": doc_id,
            "create_vector_store": True,
            "create_graph": True,
            "collection_name": "default"
        }
        response = requests.post(f"{BASE_URL}/documents/process", json=payload)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"处理状态: {data.get('status', 'N/A')}")
            print(f"文本块数量: {data.get('chunk_count', 'N/A')}")
            print("✓ 文档处理成功\n")
        else:
            print(f"✗ 文档处理失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 文档处理失败: {e}\n")

def test_get_documents():
    """测试获取文档列表"""
    print("=== 测试获取文档列表 ===")
    try:
        response = requests.get(f"{BASE_URL}/documents/list")
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"文档数量: {len(data) if isinstance(data, list) else 0}")
            print("✓ 获取文档列表成功\n")
        else:
            print(f"✗ 获取文档列表失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 获取文档列表失败: {e}\n")

def test_get_stats():
    """测试获取统计信息"""
    print("=== 测试获取统计信息 ===")
    try:
        response = requests.get(f"{BASE_URL}/documents/stats")
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"总文档数: {data.get('total', 'N/A')}")
            print(f"已完成: {data.get('completed', 'N/A')}")
            print(f"处理中: {data.get('processing', 'N/A')}")
            print("✓ 获取统计信息成功\n")
        else:
            print(f"✗ 获取统计信息失败: {response.text}\n")
    except Exception as e:
        print(f"✗ 获取统计信息失败: {e}\n")

def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*50)
    print("智能客服系统 API 测试")
    print("="*50 + "\n")
    
    # 等待服务启动
    print("等待服务启动...")
    time.sleep(3)
    
    # 运行测试
    test_health_check()
    
    # 聊天功能测试
    conversation_id = test_send_message()
    time.sleep(2)
    
    if conversation_id:
        test_get_conversations()
    
    # 文档功能测试
    doc_id = test_upload_document()
    time.sleep(2)
    
    if doc_id:
        test_process_document(doc_id)
        time.sleep(3)
    
    test_get_documents()
    test_get_stats()
    
    print("="*50)
    print("测试完成")
    print("="*50)

if __name__ == "__main__":
    run_all_tests()