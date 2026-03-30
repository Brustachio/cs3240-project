from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# Create your models here.
class Profile(models.Model):
    ROLE_CHOICES = [
        ('member', 'Member'),   # normal users
        ('cio', 'CIO'),     # admin
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=10, 
        choices=ROLE_CHOICES, 
        blank=True,
        null = True)
    image_url = models.CharField(max_length=500, blank=True, null=True, help_text="S3 URL for user profile image. Set by S3 integration.")

    # To-string method for class Profile
    def __str__(self):
        return f"{self.user.username} - {self.role}"
    
class CIO(models.Model):
    STATUS_CHOICES=[
        ('public', 'Public'),
        ('hidden', 'Hidden'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='hidden')
    image_url = models.CharField(max_length=500, blank=True, null=True, help_text="S3 URL for CIO profile image. Set by S3 integration.")
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cios')

    # to string
    def __str__(self):
        return self.name
    
class Membership(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    cio = models.ForeignKey(CIO, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)

    def __str__(self):
        return f"{self.user.username} -> {self.cio.name} ({self.status})"
    

class Event(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    date = models.DateTimeField()

    cio = models.ForeignKey(CIO, on_delete=models.CASCADE, related_name='events')

    def __str__(self):
        return self.title
    
# Automatically create a profile when a user is created
@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)