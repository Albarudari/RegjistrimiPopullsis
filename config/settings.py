
import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

# E lexon fajllin .env
load_dotenv(BASE_DIR / ".env")


SECRET_KEY = 'django-insecure-5u8o3npvo6n&2=-j&fhs56@hoddf&-m460r__fvz^_)fnlt++k'
DEBUG = True
ALLOWED_HOSTS = []




MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'config.urls'


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'pages.login.context_processors.roles',
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'


# Databaza
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
    }
}


# Kontrolli i password-it
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
    {
        'NAME': 'pages.login.validators.LetterNumberSymbolValidator',
    },
]


# Gjuha dhe ora
LANGUAGE_CODE = 'en-us'
TIME_ZONE = "Europe/Belgrade"
USE_I18N = True
USE_TZ = True


# CSS, JavaScript dhe fotot
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]


# Email per testim
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


# apps that are installed
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_countries',
    'pages',
]


# Kyqja dhe dalja nga sistemi
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'after_login'
LOGOUT_REDIRECT_URL = 'login'


# Modeli i perdoruesit
AUTH_USER_MODEL = "pages.User"


# Menyra e kyqjes
AUTHENTICATION_BACKENDS = [
    "pages.login.backends.PersonalNumberBackend",
]


# Google Maps API key
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

# dokumentet e ngarkuara: ruhen ketu, jashte static, pa link publik
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"
