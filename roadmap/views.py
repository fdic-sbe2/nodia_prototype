
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import Node, NodeConnection, Subject


def home(request):
    return render(request, "roadmap/nodia_home.html", {
        "subjects": Subject.objects.order_by("id"),
    })


def node_tree(request):
    subjects = list(Subject.objects.order_by("id"))
    unassigned_available = Node.objects.filter(subject__isnull=True).exists()
    requested_subject = request.GET.get("subject")

    if requested_subject == "unassigned" and unassigned_available:
        subject = None
        subject_label = "未分類"
        nodes_queryset = Node.objects.filter(subject__isnull=True)
    else:
        subject = next(
            (item for item in subjects if str(item.pk) == requested_subject),
            subjects[0] if subjects else None,
        )
        subject_label = subject.name if subject else "教科がありません"
        nodes_queryset = Node.objects.filter(subject=subject) if subject else Node.objects.none()

    nodes = list(nodes_queryset.select_related("parent").order_by("id"))
    node_ids = {node.pk for node in nodes}
    children = {}
    for node in nodes:
        parent_id = node.parent_id if node.parent_id in node_ids else None
        children.setdefault(parent_id, []).append(node)

    tree_nodes = []
    visited = set()
    stack = [(node, 0) for node in reversed(children.get(None, []))]
    while stack:
        node, depth = stack.pop()
        if node.pk in visited:
            continue
        visited.add(node.pk)
        tree_nodes.append({"node": node, "depth": depth})
        stack.extend(
            (child, depth + 1)
            for child in reversed(children.get(node.pk, []))
        )
    for node in nodes:
        if node.pk not in visited:
            tree_nodes.append({"node": node, "depth": 0})

    selected_node = next(
        (node for node in nodes if str(node.pk) == request.GET.get("node")),
        nodes[0] if nodes else None,
    )
    blocked_parent_ids = set()
    if selected_node:
        blocked_parent_ids.add(selected_node.pk)
        descendants = list(children.get(selected_node.pk, []))
        while descendants:
            descendant = descendants.pop()
            if descendant.pk in blocked_parent_ids:
                continue
            blocked_parent_ids.add(descendant.pk)
            descendants.extend(children.get(descendant.pk, []))
    editable_parent_nodes = [
        item for item in tree_nodes if item["node"].pk not in blocked_parent_ids
    ]
    connections = NodeConnection.objects.filter(
        from_node__in=nodes,
        to_node__in=nodes,
    ).select_related("from_node", "to_node")
    node_catalog = [
        {
            "id": node.pk,
            "name": node.name,
            "subject_id": node.subject_id,
            "subject_name": node.subject.name if node.subject_id else "未分類",
        }
        for node in Node.objects.select_related("subject").order_by("id")
    ]

    return render(request, "roadmap/canvas.html", {
        "subjects": subjects,
        "subject": subject,
        "subject_key": subject.pk if subject else "unassigned",
        "subject_label": subject_label,
        "unassigned_available": unassigned_available,
        "tree_nodes": tree_nodes,
        "nodes": nodes,
        "connections": connections,
        "selected_node": selected_node,
        "editable_parent_nodes": editable_parent_nodes,
        "node_types": Node.NODE_TYPES,
        "node_catalog": node_catalog,
    })


def add_subject(request):
    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            Subject.objects.create(name=name)
    return redirect("home")


def roadmap(request):
    return render(request, "roadmap/workspace.html")


def add_node(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        subject_id = request.POST.get("subject_id")
        parent_id = request.POST.get("parent_id")
        subject = None
        parent = None

        if subject_id and subject_id != "unassigned":
            subject = get_object_or_404(Subject, pk=subject_id)
        if parent_id:
            parent = get_object_or_404(Node, pk=parent_id)
            if parent.subject_id != (subject.pk if subject else None):
                return JsonResponse({"status": "error", "message": "親ノードの教科が一致しません"}, status=400)
        if name:
            Node.objects.create(name=name, subject=subject, parent=parent)
    return redirect("node_tree")


def edit_node(request):
    if request.method != "POST":
        return redirect("node_tree")

    node = get_object_or_404(Node, pk=request.POST.get("id"))
    subject_key = node.subject_id or "unassigned"
    destination = f"{reverse('node_tree')}?subject={subject_key}&node={node.pk}"
    name = request.POST.get("name", "").strip()
    content = request.POST.get("content", "")
    node_type = request.POST.get("node_type", Node.TYPE_NORMAL)
    parent_id = request.POST.get("parent_id", "").strip()

    if not name:
        messages.error(request, "ノード名を入力してください。")
        return redirect(destination)

    valid_node_types = {value for value, _label in Node.NODE_TYPES}
    if node_type not in valid_node_types:
        messages.error(request, "ノードの種類を選び直してください。")
        return redirect(destination)

    parent = None
    if parent_id:
        parent = get_object_or_404(Node, pk=parent_id)
        if parent.subject_id != node.subject_id:
            messages.error(request, "親ノードは同じ教科から選んでください。")
            return redirect(destination)

        ancestor = parent
        while ancestor:
            if ancestor.pk == node.pk:
                messages.error(request, "自分自身や子孫を親ノードにはできません。")
                return redirect(destination)
            ancestor = ancestor.parent

    node.name = name
    node.content = content
    node.node_type = node_type
    node.parent = parent
    node.save(update_fields=["name", "content", "node_type", "parent"])
    messages.success(request, "ノードを更新しました。")
    return redirect(destination)


def update_node(request):
    if request.method == "POST":
        node = get_object_or_404(Node, pk=request.POST.get("id"))
        node.x = request.POST.get("x")
        node.y = request.POST.get("y")
        node.save(update_fields=["x", "y"])
        return JsonResponse({"status": "ok"})
    return JsonResponse({"status": "error"}, status=400)


def add_connection(request):
    if request.method == "POST":
        from_node = get_object_or_404(Node, pk=request.POST.get("from_id"))
        to_node = get_object_or_404(Node, pk=request.POST.get("to_id"))
        NodeConnection.objects.create(
            from_node=from_node,
            to_node=to_node,
            from_position=float(request.POST.get("from_position", 0.25)),
            to_position=float(request.POST.get("to_position", 0.75)),
        )
        return JsonResponse({"status": "ok"})
    return JsonResponse({"status": "error"}, status=400)


def update_connection(request):
    if request.method == "POST":
        connection = get_object_or_404(NodeConnection, pk=request.POST.get("id"))
        connection.from_position = float(request.POST.get("from_position"))
        connection.to_position = float(request.POST.get("to_position"))
        connection.save(update_fields=["from_position", "to_position"])
        return JsonResponse({"status": "ok"})
    return JsonResponse({"status": "error"}, status=400)


def delete_connection(request):
    if request.method == "POST":
        connection = get_object_or_404(NodeConnection, pk=request.POST.get("id"))
        connection.delete()
        return JsonResponse({"status": "ok"})
    return JsonResponse({"status": "error"}, status=400)