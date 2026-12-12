from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("booking", "0001_initial")]
    operations = [
        migrations.AlterField(model_name="reservation", name="purpose", field=models.CharField(max_length=240, verbose_name="Цель использования")),
    ]
