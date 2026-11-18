from django.db import models


class Subject(models.Model):
    
    name = models.CharField(max_length=100)


class Node(models.Model):
    TYPE_NORMAL = "normal"
    TYPE_CALCULATOR = "calculator"
    TYPE_GEOMETRY = "geometry"
    TYPE_PROBLEM = "problem"
    TYPE_EXPLANATION = "explanation"
    NODE_TYPES = [
        (TYPE_NORMAL, "通常"),
        (TYPE_CALCULATOR, "計算機"),
        (TYPE_GEOMETRY, "図形"),
        (TYPE_PROBLEM, "問題"),
        (TYPE_EXPLANATION, "解説"),
    ]

    name = models.CharField(max_length=100)

    node_type = models.CharField(
        max_length=50,
        choices=NODE_TYPES,
        default=TYPE_NORMAL,
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        related_name="nodes",
        null=True,
        blank=True,
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="children",
        null=True,
        blank=True,
    )
    content = models.TextField(blank=True)
    x = models.FloatField(default=100)
    y = models.FloatField(default=100)

    def __str__(self):
        return self.name
    
class NodeConnection(models.Model):

    from_node = models.ForeignKey(
        Node,
        on_delete=models.CASCADE,
        related_name="connections_from"
    )

    to_node = models.ForeignKey(
        Node,
        on_delete=models.CASCADE,
        related_name="connections_to"
    )

    from_position = models.FloatField(
        default=0.25
    )

    to_position = models.FloatField(
        default=0.75
    )








