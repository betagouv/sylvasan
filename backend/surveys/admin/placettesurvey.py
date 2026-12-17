from typing import ClassVar

from django.contrib import admin

from simple_history.admin import SimpleHistoryAdmin

from surveys.models import Placette, PlacetteLevel, PlacetteNode, PlacetteSurvey


class PlacetteLevelInline(admin.TabularInline):
    model = PlacetteLevel
    extra = 0
    fields = ("name", "parent_level", "order", "min_instances", "max_instances", "is_active")
    show_change_link = True


class PlacetteNodeInline(admin.TabularInline):
    model = PlacetteNode
    extra = 0
    fields = ("level", "parent", "label", "lat", "lon", "is_active")
    show_change_link = True


@admin.register(PlacetteLevel)
class PlacetteLevelAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "placette_survey",
        "parent_level",
        "order",
        "activity_icon",
    )
    list_filter = (
        "is_active",
        "placette_survey",
    )
    search_fields = ("name",)
    fields = (
        "placette_survey",
        "parent_level",
        "name",
        "order",
        "min_instances",
        "max_instances",
        "json_schema",
        "is_active",
    )


@admin.register(PlacetteSurvey)
class PlacetteSurveyAdmin(admin.ModelAdmin):
    list_display = ("title", "organisation", "pole", "is_published", "activity_icon")
    list_filter = ("is_published", "is_active", "organisation")
    search_fields = ("title",)
    inlines: ClassVar = [PlacetteLevelInline]


@admin.register(Placette)
class PlacetteAdmin(SimpleHistoryAdmin):
    list_display = ("label", "survey", "pole", "commune", "lat", "lon", "activity_icon")
    list_filter = ("is_active", "survey")
    search_fields = ("label", "code", "commune__code_insee", "commune__nom")
    autocomplete_fields = ("commune",)
    filter_horizontal = ("accessors",)
    inlines: ClassVar = [PlacetteNodeInline]
