from django.db import models


class UploadedImage(models.Model):
    """Model to store uploaded ingredient images."""
    image = models.ImageField(upload_to='uploads/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Upload {self.id} - {self.uploaded_at.strftime('%Y-%m-%d %H:%M')}"
