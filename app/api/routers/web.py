"""Transporte HTTP · web."""
from app.web.rendering import render_page
from fastapi import APIRouter, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
router = APIRouter()

@router.get('/', response_class=HTMLResponse, include_in_schema=False)
async def index():
    return render_page()

@router.get('/docs', include_in_schema=False)
async def docs(request: Request):
    return get_swagger_ui_html(openapi_url='openapi.json', title=request.app.title)
