from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
from app.services.rag.rag_service import rag_service
from loguru import logger
import os
from app.core.config import settings

router = APIRouter()

@router.post('/upload')
async def upload_document(file: UploadFile = File(...)):
    '''上传并索引文档'''
    try:
        # 保存文件
        file_path = f'data/documents/{file.filename}'
        os.makedirs('data/documents', exist_ok=True)
        
        with open(file_path, 'wb') as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f'文件已保存: {file.filename}')
        
        # 处理并索引文档
        success = rag_service.process_and_index_file(file_path, {
            'filename': file.filename,
            'size': len(content)
        })
        
        if success:
            return {
                'status': 'success',
                'filename': file.filename,
                'message': '文档上传并索引成功'
            }
        else:
            return {
                'status': 'partial',
                'filename': file.filename,
                'message': '文档已上传但索引失败'
            }
    
    except Exception as e:
        logger.error(f'文档上传失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/list')
async def list_documents():
    '''列出所有文档'''
    try:
        docs_dir = 'data/documents'
        if not os.path.exists(docs_dir):
            return {'documents': []}
        
        files = os.listdir(docs_dir)
        documents = []
        for f in files:
            file_path = os.path.join(docs_dir, f)
            if os.path.isfile(file_path):
                documents.append({
                    'filename': f,
                    'size': os.path.getsize(file_path),
                    'path': file_path
                })
        
        return {'documents': documents}
    
    except Exception as e:
        logger.error(f'列出文档失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.delete('/{filename}')
async def delete_document(filename: str):
    '''删除文档'''
    try:
        file_path = f'data/documents/{filename}'
        if os.path.exists(file_path):
            os.remove(file_path)
            return {'status': 'success', 'message': f'{filename} 已删除'}
        else:
            raise HTTPException(status_code=404, detail='文件不存在')
    
    except Exception as e:
        logger.error(f'删除文档失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))
