from django.test import TestCase
from django.urls import reverse

from .models import Node, Subject


class LearningWorkspaceTests(TestCase):
    def setUp(self):
        self.subject = Subject.objects.create(name="数学")
        self.parent = Node.objects.create(
            name="数と式",
            subject=self.subject,
            content="数式を学びます。",
        )
        self.calculator = Node.objects.create(
            name="計算機",
            node_type=Node.TYPE_CALCULATOR,
            subject=self.subject,
            parent=self.parent,
            content="四則演算と括弧を使った計算ができます。",
        )
        self.other_subject = Subject.objects.create(name="国語")
        self.other_node = Node.objects.create(
            name="物語文",
            subject=self.other_subject,
        )

    def test_home_displays_all_subjects(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "数学")
        self.assertContains(response, "国語")
        self.assertContains(response, "学習")
        self.assertContains(response, "data-canvas-world")
        self.assertContains(response, "data-canvas-item")
        self.assertContains(response, "/static/roadmap/canvas.js")
        self.assertContains(response, "/static/roadmap/canvas.css")
        self.assertContains(
            response,
            f'href="{reverse("node_tree")}?subject={self.subject.pk}"',
        )
        self.assertNotContains(response, "スタートアップノード")

    def test_subject_tree_and_selected_node_are_rendered(self):
        response = self.client.get(
            reverse("node_tree"),
            {"subject": self.subject.pk, "node": self.calculator.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "数と式")
        self.assertContains(response, "計算機")
        self.assertContains(response, "data-canvas-world")
        self.assertContains(response, "data-canvas-item")
        self.assertContains(response, "四則演算と括弧を使った計算ができます。")
        self.assertContains(response, 'data-node-type="calculator"')
        self.assertNotContains(response, "物語文")

    def test_initial_subjects_and_math_tools_are_seeded(self):
        names = set(Subject.objects.values_list("name", flat=True))
        self.assertTrue({"国語", "数学", "英語", "理科", "社会"}.issubset(names))
        self.assertTrue(
            Node.objects.filter(
                subject__name="数学",
                node_type=Node.TYPE_CALCULATOR,
            ).exists()
        )
        self.assertTrue(
            Node.objects.filter(
                subject__name="数学",
                node_type=Node.TYPE_GEOMETRY,
            ).exists()
        )

    def test_problem_node_uses_the_shared_learning_content_panel(self):
        problem = Node.objects.create(
            name="確認問題",
            node_type=Node.TYPE_PROBLEM,
            subject=self.subject,
            content="x + 2 = 5 のとき、x を求めましょう。",
        )

        response = self.client.get(
            reverse("node_tree"),
            {"subject": self.subject.pk, "node": problem.pk},
        )

        self.assertContains(response, "問題 · 数学")
        self.assertContains(response, "x + 2 = 5 のとき、x を求めましょう。")

    def test_add_node_attaches_subject_and_parent(self):
        response = self.client.post(
            reverse("add_node"),
            {
                "name": "一次方程式",
                "subject_id": self.subject.pk,
                "parent_id": self.parent.pk,
            },
        )

        node = Node.objects.get(name="一次方程式")
        self.assertEqual(node.subject, self.subject)
        self.assertEqual(node.parent, self.parent)
        self.assertEqual(response.status_code, 302)

    def test_add_node_rejects_parent_from_another_subject(self):
        response = self.client.post(
            reverse("add_node"),
            {
                "name": "不正な配置",
                "subject_id": self.subject.pk,
                "parent_id": self.other_node.pk,
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Node.objects.filter(name="不正な配置").exists())
