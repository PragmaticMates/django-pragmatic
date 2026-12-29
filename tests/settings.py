SECRET_KEY = 'test'
USE_TZ = True
TIME_ZONE = 'UTC'
DATE_FORMAT = '%d.%m.%Y'
DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'django.contrib.auth',
    'django.contrib.messages',
    'django_filters',
    'pragmatic',
]
