"""操作日志 API"""

from flask import Blueprint, request, jsonify, Response
from app.models import OperationLog

logs_bp = Blueprint('logs', __name__)


@logs_bp.route('/logs', methods=['GET'])
def list_logs():
    """获取日志列表（分页 + 筛选）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    log_level = request.args.get('level', '')
    category = request.args.get('category', '')
    search = request.args.get('search', '')

    query = OperationLog.query
    if log_level:
        query = query.filter_by(log_level=log_level)
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(OperationLog.message.like(f'%{search}%'))

    pagination = query.order_by(OperationLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    export = request.args.get('export', '')
    if export == 'csv':
        import csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['时间', '级别', '分类', '消息'])
        # 导出当前筛选条件下的所有记录
        all_logs = query.order_by(OperationLog.created_at.desc()).limit(10000).all()
        for log in all_logs:
            writer.writerow([
                log.created_at.isoformat() if log.created_at else '',
                log.log_level,
                log.category,
                log.message,
            ])
        output.seek(0)
        return Response(
            output.getvalue().encode('utf-8-sig'),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=operation_logs.csv'},
        )

    return jsonify({
        'data': [log.to_dict() for log in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })
