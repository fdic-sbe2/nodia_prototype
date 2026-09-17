
# Djangoから「HTMLを表示する機能」を持ってくる
from django.shortcuts import render, redirect

# データベースのテーブル（Subject / Node / NodeConnection）を使えるようにする
from .models import Subject, Node, NodeConnection

# JavaScriptに「処理成功・失敗」を返すための機能
from django.http import JsonResponse


# ========================================
# ホーム画面を表示する
# ========================================

def home(request):

    # DBからSubjectを全部取得する
    subjects = Subject.objects.all()

    # DBからNodeを全部取得する
    nodes = Node.objects.all()


    # home.htmlを表示する
    # そのとき、subjectsとnodesをHTMLに渡す
    return render(request, "roadmap/nodia_home.html", {
        "subjects": subjects,
        "nodes": nodes
    })


# ========================================
# ノードツリー画面を表示する
# ========================================

def node_tree(request):

    # DBからノードを全部取得する
    nodes = Node.objects.all()

    # DBから「ノード同士の接続」を全部取得する
    connections = NodeConnection.objects.all()


    # node_tree.htmlを表示する
    # ノードと接続情報の両方をHTMLへ渡す
    return render(request, "roadmap/canvas.html", {
        "nodes": nodes,
        "connections": connections
    })


# ========================================
# 教科を追加する
# ========================================

def add_subject(request):

    # ページからPOSTでデータが送られてきた場合
    if request.method == "POST":

        # 送られてきた「name」というデータを取り出す
        name = request.POST.get("name")


        # 名前が空でなければ
        if name:

            # DBに新しいSubjectを作る
            Subject.objects.create(name=name)


    # 処理が終わったらホーム画面へ戻る
    return redirect("home")


# ========================================
# ロードマップ画面を表示する
# ========================================

def roadmap(request):

    # roadmap_.htmlを表示する
    return render(request, "roadmap/workspace.html")


# ========================================
# ノードを追加する
# ========================================

def add_node(request):

    # POSTでデータが送られてきた場合
    if request.method == "POST":

        # 送られてきたノード名を取り出す
        name = request.POST.get("name")


        # 名前が空でなければ
        if name:

            # DBに新しいNodeを作る
            Node.objects.create(name=name)


    # 処理が終わったらロードマップへ戻る
    return redirect("roadmap")


# ========================================
# ノードの位置を保存する
# ========================================

def update_node(request):

    # POSTで位置情報が送られてきた場合
    if request.method == "POST":

        # どのノードかを調べるためIDを受け取る
        node_id = request.POST.get("id")

        # ノードのX座標を受け取る
        x = request.POST.get("x")

        # ノードのY座標を受け取る
        y = request.POST.get("y")


        # IDを使ってDBから対象のNodeを探す
        node = Node.objects.get(id=node_id)


        # ノードの位置を変更する
        node.x = x
        node.y = y


        # 変更した位置をDBに保存する
        node.save()


        # JavaScriptへ「保存成功」と返す
        return JsonResponse({
            "status": "ok"
        })


    # POSTではなかった場合
    # JavaScriptへ「失敗」と返す
    return JsonResponse({
        "status": "error"
    }, status=400)


# ========================================
# ノード同士を接続する
# ========================================

def add_connection(request):

    if request.method == "POST":

        from_id = request.POST.get("from_id")

        to_id = request.POST.get("to_id")

        from_position = request.POST.get(
            "from_position"
        )

        to_position = request.POST.get(
            "to_position"
        )


        from_node = Node.objects.get(
            id=from_id
        )

        to_node = Node.objects.get(
            id=to_id
        )


        NodeConnection.objects.create(

            from_node=from_node,

            to_node=to_node,

            from_position=float(
                from_position
            ),

            to_position=float(
                to_position
            )

        )


        return JsonResponse({
            "status": "ok"
        })


    return JsonResponse({
        "status": "error"
    }, status=400)



# ========================================
# 接続点の位置を保存する
# ========================================

def update_connection(request):

    if request.method == "POST":

        connection_id = request.POST.get(
            "id"
        )

        from_position = request.POST.get(
            "from_position"
        )

        to_position = request.POST.get(
            "to_position"
        )


        connection = NodeConnection.objects.get(
            id=connection_id
        )


        connection.from_position = float(
            from_position
        )

        connection.to_position = float(
            to_position
        )


        connection.save()


        return JsonResponse({
            "status": "ok"
        })


    return JsonResponse({
        "status": "error"
    }, status=400)



# ========================================
# ノード線を削除する
# ========================================

def delete_connection(request):

    if request.method == "POST":

        connection_id = request.POST.get(
            "id"
        )


        connection = NodeConnection.objects.get(
            id=connection_id
        )


        connection.delete()


        return JsonResponse({
            "status": "ok"
        })


    return JsonResponse({
        "status": "error"
    }, status=400)