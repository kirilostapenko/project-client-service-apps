from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('courses', '0005_course_latitude_course_location_course_longitude')]
    operations = [migrations.AddField(model_name='user', name='google_id', field=models.CharField(max_length=255, null=True, blank=True, unique=True))]
