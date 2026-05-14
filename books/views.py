from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .models import Book, Author, Borrowing
from .forms import BorrowingForm, UserRegistrationForm
from datetime import timedelta


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Automatically log in after registration
            messages.success(request, f'Welcome {user.username}! You have successfully registered.')
            return redirect('books:book_list')
        else:
            for error in form.errors.values():
                messages.error(request, error)
    else:
        form = UserRegistrationForm()
    return render(request, 'books/register.html', {'form': form})
def book_list(request):
    books = Book.objects.select_related('author').all()
    search_query = request.GET.get('search', '')
    if search_query:
        books = books.filter(
            Q(title__icontains=search_query) |
            Q(author__name__icontains=search_query) |
            Q(isbn__icontains=search_query)
        )
    availability = request.GET.get('availability', '')
    if availability == 'available':
        books = books.filter(available_copies__gt=0)
    return render(request, 'books/book_list.html', {
        'books': books,
        'search_query': search_query,
        'availability': availability,
    })
def book_detail(request, book_id):
    book = get_object_or_404(Book.objects.select_related('author'), id=book_id)
    return render(request, 'books/book_detail.html', {'book': book})
@login_required
def borrow_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    if not book.is_available():
        messages.error(request, 'This book is not available.')
        return redirect('books:book_detail', book_id=book.id)
    existing = Borrowing.objects.filter(
        user=request.user, book=book, status__in=['active', 'overdue']
    ).exists()
    if existing:
        messages.error(request, 'You already have this book borrowed.')
        return redirect('books:book_detail', book_id=book.id)
    if request.method == 'POST':
        form = BorrowingForm(request.POST)
        if form.is_valid():
            borrowing = Borrowing(
                user=request.user,
                book=book,
                due_date=timezone.now() + timedelta(days=form.cleaned_data['borrowing_days'])
            )
            if book.borrow_book():
                borrowing.save()
                messages.success(request, f'Successfully borrowed "{book.title}"')
                return redirect('books:user_borrowings')
    else:
        form = BorrowingForm()
    return render(request, 'books/borrow_book.html', {'book': book, 'form': form})
@login_required
def return_book(request, borrowing_id):
    borrowing = get_object_or_404(Borrowing, id=borrowing_id, user=request.user)
    if request.method == 'POST':
        borrowing.status = 'returned'
        borrowing.returned_date = timezone.now()
        if borrowing.is_overdue():
            borrowing.fine_amount = borrowing.calculate_fine()
        borrowing.save()
        borrowing.book.return_book()
        messages.success(request, f'Successfully returned "{borrowing.book.title}"')
        return redirect('books:user_borrowings')
    return render(request, 'books/return_book.html', {'borrowing': borrowing})
@login_required
def user_borrowings(request):
    active = request.user.borrowings.filter(status__in=['active', 'overdue'])
    history = request.user.borrowings.filter(status='returned')[:10]
    return render(request, 'books/user_borrowings.html', {
        'active_borrowings': active,
        'borrowing_history': history,
    })
def author_detail(request, author_id):
    author = get_object_or_404(Author, id=author_id)
    books = author.books.all()
    return render(request, 'books/author_detail.html', {'author': author, 'books': books})
from django.contrib.auth import logout
from django.shortcuts import redirect
def custom_logout(request):
    logout(request)
    return redirect('books:book_list')