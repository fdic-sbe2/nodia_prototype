from django.db import models


class Subject(models.Model):
    
    name = models.CharField(max_length=100)


class Node(models.Model):

    name = models.CharField(max_length=100)

    node_type = models.CharField(
        max_length=50,
        default="normal"
    )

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










