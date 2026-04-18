from flask import Blueprint, jsonify
from flask_login import login_required, current_user

from ..extensions import db
from ..models.notification import Notification

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/notifications')
@login_required
def notifications():
    rows = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20).all()
    )
    return jsonify([n.to_dict() for n in rows])


@api_bp.route('/notifications/read-all', methods=['POST'])
@login_required
def mark_all_read():
    Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()
    return jsonify({'ok': True})


@api_bp.route('/notifications/read/<int:nid>', methods=['POST'])
@login_required
def mark_one_read(nid):
    n = Notification.query.filter_by(
        id=nid, user_id=current_user.id
    ).first_or_404()
    n.is_read = True
    db.session.commit()
    return jsonify({'ok': True})
