import os
from flask import Blueprint, render_template, redirect, url_for, current_app
from flask_login import current_user

public_bp = Blueprint('public', __name__)


@public_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    campus_image_exists = os.path.exists(
        os.path.join(current_app.static_folder, 'images', 'campus.jpg')
    )
    return render_template('index.html',
                           campus_image_exists=campus_image_exists)
