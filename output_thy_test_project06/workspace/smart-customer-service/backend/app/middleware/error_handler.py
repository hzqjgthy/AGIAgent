from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from loguru import logger
from typing import Union
from pydantic import ValidationError

class AppException(Exception):
    """应用基础异常类"""
    def __init__(
        self,
        message: str,
        code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Union[dict, str] = None
    ):
        self.message = message
        self.code = code
        self.details = details
        super().__init__(message)

class NotFoundException(AppException):
    """资源未找到异常"""
    def __init__(self, message: str = '资源不存在', details: dict = None):
        super().__init__(
            message=message,
            code=status.HTTP_404_NOT_FOUND,
            details=details
        )

class BadRequestException(AppException):
    """错误请求异常"""
    def __init__(self, message: str = '请求错误', details: dict = None):
        super().__init__(
            message=message,
            code=status.HTTP_400_BAD_REQUEST,
            details=details
        )

class UnauthorizedException(AppException):
    """未授权异常"""
    def __init__(self, message: str = '未授权访问'):
        super().__init__(
            message=message,
            code=status.HTTP_401_UNAUTHORIZED
        )

class ForbiddenException(AppException):
    """禁止访问异常"""
    def __init__(self, message: str = '禁止访问'):
        super().__init__(
            message=message,
            code=status.HTTP_403_FORBIDDEN
        )

class ConflictException(AppException):
    """冲突异常"""
    def __init__(self, message: str = '资源冲突', details: dict = None):
        super().__init__(
            message=message,
            code=status.HTTP_409_CONFLICT,
            details=details
        )

def add_exception_handlers(app: FastAPI):
    """添加异常处理器"""
    
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """处理应用自定义异常"""
        logger.error(f'AppException: {exc.message} - {exc.details}')
        
        return JSONResponse(
            status_code=exc.code,
            content={
                'success': False,
                'message': exc.message,
                'details': exc.details,
                'path': str(request.url)
            }
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
    ):
        """处理请求验证异常"""
        logger.error(f'Validation Error: {exc.errors()}')
        
        # 格式化错误信息
        formatted_errors = []
        for error in exc.errors():
            field = '.'.join(str(loc) for loc in error['loc'] if loc != 'body')
            formatted_errors.append({
                'field': field,
                'message': error['msg'],
                'type': error['type']
            })
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                'success': False,
                'message': '请求参数验证失败',
                'details': formatted_errors,
                'path': str(request.url)
            }
        )
    
    @app.exception_handler(ValidationError)
    async def pydantic_validation_exception_handler(
        request: Request,
        exc: ValidationError
    ):
        """处理Pydantic验证异常"""
        logger.error(f'Pydantic Validation Error: {exc.errors()}')
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                'success': False,
                'message': '数据验证失败',
                'details': exc.errors(),
                'path': str(request.url)
            }
        )
    
    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """处理值错误"""
        logger.error(f'ValueError: {str(exc)}')
        
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                'success': False,
                'message': '数据处理错误',
                'details': str(exc),
                'path': str(request.url)
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """处理所有未捕获的异常"""
        logger.error(f'Unhandled Exception: {type(exc).__name__} - {str(exc)}')
        logger.exception(exc)
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                'success': False,
                'message': '服务器内部错误',
                'details': str(exc) if app.debug else '请联系管理员',
                'path': str(request.url)
            }
        )