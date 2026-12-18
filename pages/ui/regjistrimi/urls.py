from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="regjistrimi_home"),
    path("building/start/", views.building_start, name="regjistrimi_building_start"),
    path("building/<str:reference>/", views.building, name="regjistrimi_building"),
    path("building/<str:reference>/dwelling/", views.dwelling, name="regjistrimi_dwelling"),
    path("building/<str:reference>/documents/", views.documents, name="regjistrimi_documents"),
    path("building/<str:reference>/household/", views.household, name="regjistrimi_household"),
    path("building/<str:reference>/agriculture/", views.agriculture, name="regjistrimi_agriculture"),
    path("building/<str:reference>/people/", views.people, name="regjistrimi_people"),
    path("building/<str:reference>/people/<int:member_id>/", views.person, name="regjistrimi_person"),
    path("building/<str:reference>/abroad/", views.abroad, name="regjistrimi_abroad"),
    path("building/<str:reference>/war/", views.war, name="regjistrimi_war"),
    path("building/<str:reference>/review/", views.review, name="regjistrimi_review"),
    path("documents/<int:document_id>/", views.document_file, name="regjistrimi_document_file"),

    # kontrolli i ID-se dhe i dokumenteve te prones nga stafi
    path("verification/", views.verification, name="regjistrimi_verification"),
    path("verification/<str:kind>/<int:item_id>/", views.verification_action, name="regjistrimi_verification_action"),
]