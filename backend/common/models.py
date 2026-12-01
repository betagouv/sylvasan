from django.db import models


class Commune(models.Model):
    class Meta:
        verbose_name = "commune"

    code_insee = models.CharField("code INSEE", max_length=5, unique=True)
    nom = models.CharField("nom")
    dep = models.CharField("département", max_length=3)

    def __str__(self):
        return f"{self.nom} ({self.code_insee})"
