from django.contrib import admin
from .models import Node, NodeConnection, Subject

admin.site.register(Subject)
admin.site.register(Node)
admin.site.register(NodeConnection)
