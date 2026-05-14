from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
class Author(models.Model):
    name = models.CharField(max_length=200)
    bio = models.TextField(blank=True, null=True)
    birth_date = models.DateField(blank=True, null=True)
    def __str__(self):
        return self.name
    class Meta:
        ordering = ['name']
class Book(models.Model):
    title = models.CharField(max_length=300)
    isbn = models.CharField('ISBN', max_length=13, unique=True)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, 
                               related_name='books')
    publisher = models.CharField(max_length=200, blank=True)
    publication_year = models.IntegerField()
    description = models.TextField(blank=True)
    total_copies = models.IntegerField(default=1)
    available_copies = models.IntegerField(default=1)
    def __str__(self):
        return self.title
    def is_available(self):
        return self.available_copies > 0
    def borrow_book(self):
        if self.available_copies > 0:
            self.available_copies -= 1
            self.save()
            return True
        return False
    def return_book(self):
        if self.available_copies < self.total_copies:
            self.available_copies += 1
            self.save()
            return True
        return False
    class Meta:
        ordering = ['title']


class Borrowing(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('returned', 'Returned'),
        ('overdue', 'Overdue'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrowings')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrowings')
    borrowed_date = models.DateTimeField(default=timezone.now)
    due_date = models.DateTimeField()
    returned_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    fine_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    def __str__(self):
        return f"{self.user.username} - {self.book.title}"
    def is_overdue(self):
        if self.status == 'active' and timezone.now() > self.due_date:
            return True
        return False
    def calculate_fine(self):
        if self.status == 'returned' or not self.is_overdue():
            return 0
        days_overdue = (timezone.now() - self.due_date).days
        return days_overdue * 1.00  # Rs1 per day
    def save(self, *args, **kwargs):
        if not self.due_date:
            self.due_date = self.borrowed_date + timedelta(days=14)
        if self.is_overdue() and self.status == 'active':
            self.status = 'overdue'
            self.fine_amount = self.calculate_fine()
        super().save(*args, **kwargs)
    class Meta:
        ordering = ['-borrowed_date']
