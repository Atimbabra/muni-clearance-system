import os
import time
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename: str) -> bool:
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    return ext in current_app.config.get('ALLOWED_EXTENSIONS', set())


def save_upload(file_storage, prefix: str = 'upload'):
    """Save a Werkzeug FileStorage; return public URL path or None."""
    if not file_storage or not getattr(file_storage, 'filename', None):
        return None
    if not allowed_file(file_storage.filename):
        return None
    ext      = file_storage.filename.rsplit('.', 1)[-1].lower()
    filename = secure_filename(f'{prefix}_{int(time.time())}.{ext}')
    dest     = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    file_storage.save(dest)
    return f'/static/uploads/{filename}'
