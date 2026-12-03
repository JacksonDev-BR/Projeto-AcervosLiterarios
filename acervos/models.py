from uuid import uuid4

from django.db import models
from django.db.models import Q


class Livro(models.Model):
    id = models.BigAutoField(primary_key=True)
    titulo = models.CharField(max_length=255)
    autor = models.CharField(max_length=255)
    editora = models.CharField(max_length=150, blank=True)
    isbn = models.CharField(max_length=20, blank=True, default='')
    ano_publicacao = models.PositiveSmallIntegerField(null=True, blank=True)
    sinopse = models.TextField(blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'livro'
        verbose_name_plural = 'livros'
        ordering = ['titulo', 'autor']
        constraints = [
            models.UniqueConstraint(
                fields=['isbn'],
                condition=~Q(isbn=''),
                name='livro_isbn_preenchido_uniq',
            ),
        ]

    def _normalizar_isbn(self):
        if self.isbn:
            self.isbn = self.isbn.replace('-', '').replace(' ', '').upper()

    def clean_fields(self, exclude=None):
        # Normaliza antes da validação de campo e da constraint de unicidade.
        self._normalizar_isbn()
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        self._normalizar_isbn()

    def save(self, *args, **kwargs):
        self._normalizar_isbn()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.titulo


class Exemplar(models.Model):
    class Status(models.TextChoices):
        DISPONIVEL = 'disponivel', 'Disponível'
        RESERVADO = 'reservado', 'Reservado'
        EMPRESTADO = 'emprestado', 'Emprestado'
        INATIVO = 'inativo', 'Inativo'

    id = models.BigAutoField(primary_key=True)
    livro = models.ForeignKey(
        Livro,
        on_delete=models.PROTECT,
        related_name='exemplares',
    )
    qr_id = models.UUIDField(default=uuid4, unique=True, editable=False)
    situacao = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.DISPONIVEL,
    )

    class Meta:
        verbose_name = 'exemplar'
        verbose_name_plural = 'exemplares'
        ordering = ['livro__titulo', 'id']
        constraints = [
            models.CheckConstraint(
                condition=Q(situacao__in=[
                    'disponivel', 'reservado', 'emprestado', 'inativo',
                ]),
                name='exemplar_situacao_valid_chk',
            ),
        ]

    def __str__(self):
        return f'{self.livro.titulo} — {self.qr_id}'
