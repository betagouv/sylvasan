# Generated manually — renommage du champ name→title sur PlacetteSurvey.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('surveys', '0016_rename_placettesurvey_protocole_to_enquete'),
    ]

    operations = [
        migrations.RenameField(
            model_name='placettesurvey',
            old_name='name',
            new_name='title',
        ),
    ]
