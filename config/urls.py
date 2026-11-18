"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from roadmap import views

urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.home, name="home"),

    path("roadmap/", views.roadmap, name="roadmap"),

    path("node-tree/", views.node_tree, name="node_tree"),

    path("add_subject/", views.add_subject, name="add_subject"),

    path("add_node/", views.add_node, name="add_node"),
    path("edit_node/", views.edit_node, name="edit_node"),

    path("update_node/", views.update_node, name="update_node"),

    path("add_connection/", views.add_connection, name="add_connection"),

    path(
        "delete_connection/",
        views.delete_connection,
        name="delete_connection"
    ),

    path(
        "update_connection/",
        views.update_connection,
        name="update_connection"
    ),

]