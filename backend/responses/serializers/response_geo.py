from rest_framework import serializers
from users.serializers import UserDisplaySerializer

from responses.models import Response


class GeoFollowUpSerializer(serializers.ModelSerializer):
    survey = serializers.SerializerMethodField()
    respondant = UserDisplaySerializer(read_only=True)

    class Meta:
        model = Response
        fields = ("id", "creation_date", "survey", "respondant")

    def get_survey(self, obj):
        follow_up = obj.survey_follow_up
        if not follow_up:
            return None
        return {
            "title": follow_up.title,
            "action_color": follow_up.action_color,
            "action_icon": follow_up.action_icon,
        }


class GeoResponseSerializer(serializers.ModelSerializer):
    lat = serializers.SerializerMethodField()
    lon = serializers.SerializerMethodField()
    survey_title = serializers.SerializerMethodField()
    respondant = UserDisplaySerializer(read_only=True)
    follow_ups = GeoFollowUpSerializer(many=True, source="follow_up_responses", read_only=True)
    display_fields = serializers.SerializerMethodField()

    class Meta:
        model = Response
        fields = (
            "id",
            "survey_id",
            "survey_title",
            "status",
            "creation_date",
            "lat",
            "lon",
            "respondant",
            "follow_ups",
            "display_fields",
        )

    def get_lat(self, obj):
        return obj.geolocation_point.y

    def get_lon(self, obj):
        return obj.geolocation_point.x

    def get_survey_title(self, obj):
        return obj.survey.title if obj.survey else None

    def get_display_fields(self, obj) -> list:
        survey = obj.survey
        if not survey or not survey.display_fields or not isinstance(survey.json_schema, dict):
            return []
        fields_by_id = {f["id"]: f for f in survey.json_schema.get("fields", []) if isinstance(f, dict) and "id" in f}
        result = []
        for field_id in survey.display_fields:
            field_def = fields_by_id.get(field_id)
            if not field_def:
                continue
            value = obj.data.get(field_id) if isinstance(obj.data, dict) else None
            if value is None or value == "":
                continue
            # TODO: Probablement on devrait whitelister certains types de champ pour
            # éviter les champs images, objets, liste d'objets, etc, et garder seulement
            # ceux lisibles avec la transformation `str`
            if isinstance(value, bool):
                # str(True) → "True" (majuscule), on force la casse JSON
                str_value = "true" if value else "false"
            else:
                str_value = str(value)
            item = {
                "label": field_def.get("label", field_id),
                "value": str_value,
            }
            if vocabulary := field_def.get("vocabulary"):
                item["vocabulary"] = vocabulary
            result.append(item)
        return result
