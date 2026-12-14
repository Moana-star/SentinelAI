from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0008_networksensor_livetelemetryevent"),
    ]

    operations = [
        migrations.CreateModel(
            name="WorkerHeartbeat",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("worker_name", models.CharField(default="research", max_length=64, unique=True)),
                ("last_seen_at", models.DateTimeField(blank=True, null=True)),
                ("last_successful_job_at", models.DateTimeField(blank=True, null=True)),
                ("last_error_at", models.DateTimeField(blank=True, null=True)),
                ("last_error", models.CharField(blank=True, max_length=500)),
                ("jobs_processed", models.PositiveBigIntegerField(default=0)),
                ("last_run_id", models.CharField(blank=True, max_length=64)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "worker heartbeat",
                "verbose_name_plural": "worker heartbeats",
            },
        ),
    ]
