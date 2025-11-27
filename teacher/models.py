# teacher/models.py

from django.db import models
from django.utils import timezone
from datetime import timedelta


class TestGroup(models.Model):
    name = models.CharField("Guruh nomi", max_length=255)
    time = models.IntegerField("Test vaqti (minutlarda)", default=30)
    time_toogle = models.BooleanField("Vaqtni yoqish/o'chirish", default=False)
    max_questions = models.IntegerField("Savollar soni")
    pdf = models.FileField("Test fayli", upload_to='tests/pdfs/')
    date = models.DateField(auto_now_add=True)
    test_id = models.CharField(max_length=6, unique=True)

    test_start_time = models.DateTimeField(null=True, blank=True)
    test_end_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"#{self.test_id},  {self.name}"


class Test(models.Model):
    group = models.ForeignKey(TestGroup, on_delete=models.CASCADE, verbose_name="Test guruhi", null=True, blank=True)
    number_of_test = models.IntegerField("Test raqami")
    
    # ✅ Changed: Store number of options (2-5) instead of 5 boolean fields
    number_of_options = models.IntegerField("Variantlar soni", default=4, null=True, blank=True)
    
    ANSWER_CHOICES = (
        ('A', 'A — 1-variant'),
        ('B', 'B — 2-variant'),
        ('C', 'C — 3-variant'),
        ('D', 'D — 4-variant'),
        ('E', 'E — 5-variant'),  # ✅ Added E option
    )

    answer = models.CharField(
        "To'g'ri javob",
        max_length=1,
        choices=ANSWER_CHOICES,
        null=True,
        blank=True
    )
    
    open_option = models.BooleanField("Ochiq javob", default=False)
    true_open_answer = models.CharField("To'g'ri ochiq javob", max_length=255, null=True, blank=True)
    
    def save(self, *args, **kwargs):
        if self.true_open_answer:
            self.true_open_answer = self.true_open_answer.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"#{self.group}: {self.number_of_test} - {self.answer} - {self.true_open_answer}"
    
    class Meta:
        unique_together = ('group', 'number_of_test')



# models.py - Add this new model

class StudentTestAttempt(models.Model):
    student_name = models.CharField("Talaba ismi", max_length=255, null=True, blank=True)
    student_id = models.CharField("Talaba ID", max_length=100, null=True, blank=True)
    group = models.ForeignKey(TestGroup, on_delete=models.CASCADE, verbose_name="Test guruhi")
    start_time = models.DateTimeField("Boshlangan vaqt", auto_now_add=True)
    end_time = models.DateTimeField("Tugagan vaqt", null=True, blank=True)
    submitted = models.BooleanField("Topshirildi", default=False)
    score = models.FloatField("Ball", null=True, blank=True)
    
    def __str__(self):
        return f"{self.student_name} - {self.group.name}"


class StudentAnswer(models.Model):
    attempt = models.ForeignKey(StudentTestAttempt, on_delete=models.CASCADE, related_name='answers')
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    selected_answer = models.CharField("Tanlangan javob", max_length=1, null=True, blank=True)
    open_answer = models.CharField("Ochiq javob", max_length=255, null=True, blank=True)
    is_correct = models.BooleanField("To'g'ri javob", default=False)
    
    def __str__(self):
        return f"{self.attempt.student_name} - Test #{self.test.number_of_test}"


# teacher/models.py - Add this model

class BotUser(models.Model):
    """Stores registered Telegram bot users"""
    telegram_id = models.BigIntegerField(unique=True, verbose_name="Telegram ID")
    full_name = models.CharField(max_length=255, verbose_name="To'liq ism")
    username = models.CharField(max_length=255, null=True, blank=True, verbose_name="Telegram username")
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name="Ro'yxatdan o'tgan vaqt")
    last_active = models.DateTimeField(auto_now=True, verbose_name="Oxirgi faollik")
    
    def __str__(self):
        return f"{self.full_name} (@{self.username or 'no_username'})"
    
    class Meta:
        verbose_name = "Bot foydalanuvchi"
        verbose_name_plural = "Bot foydalanuvchilar"
        ordering = ['-registered_at']