from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gallery", "0005_project_case_problem_zh_project_case_results_zh_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="links",
            field=models.JSONField(blank=True, default=list, editable=False),
        ),
        migrations.AddField(
            model_name="project",
            name="links_zh",
            field=models.JSONField(blank=True, default=list, editable=False),
        ),
    ]
