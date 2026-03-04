from django.urls import path
from . import views

app_name = 'myapp'

urlpatterns = [
    # Auth
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # Dashboard
    path('dashboard/', views.admin_view, name='admin_view'),

    # Pre-Employment
    path('pre-employment/', views.pre_employment_view, name='pre_employment'),
    path('edit-exam/<int:employee_id>/<int:day>/', views.edit_exam, name='edit_exam'),
    path('delete-exam/<int:pk>/', views.delete_exam_view, name='delete_exam'),

    # Masterlist
    path('masterlist/', views.masterlist_view, name='masterlist'),

    # Attendance
    path('attendance/', views.attendance_view, name='attendance'),
    path('attendance/verify/', views.attendance_verify, name='attendance_verify'),

    # Public Attendance (no login required)
    path('scan/', views.public_attendance_view, name='public_attendance'),

    # Employees
    path('register-employee/', views.register_employee_view, name='register_employee'),

    # Admin Management
    path('edit-admin/<int:id>/', views.edit_admin, name='edit_admin'),
    path('delete-admin/<int:id>/', views.delete_admin, name='delete_admin'),

    # License
    path('licenses/', views.license_view, name='license_panel'),

    # Utility
    path('fix-photos/', views.fix_photos, name='fix_photos'),
]
