# data_initial/admin.py

from django.contrib import admin
from .models import KoboToolboxConfig,LogEntry

admin.site.register(KoboToolboxConfig)
admin.site.register(LogEntry)
