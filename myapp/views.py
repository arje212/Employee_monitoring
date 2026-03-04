from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
import os, base64
import numpy as np
from io import BytesIO
from PIL import Image, ImageFile

from .models import TodoItem, Employee, AdminProfile, PreEmployment, LicenseRecord
from .forms import AdminProfileForm

ImageFile.LOAD_TRUNCATED_IMAGES = True

# ── Try to import face_recognition (optional) ──
try:
    import face_recognition
    import cv2
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False

FACE_MATCH_TOLERANCE = 0.65


# ── Helpers ──
def ensure_default_user():
    if not User.objects.filter(username="admin").exists():
        User.objects.create_superuser("admin", "admin@example.com", "admin123")


def _recompute_pass_flags(emp: PreEmployment):
    emp.passed_exam = emp.day1_pass and emp.day2_pass and emp.day3_pass and emp.day4_pass
    emp.save(update_fields=["passed_exam"])


# ── Auth Views ──
def login_view(request):
    ensure_default_user()
    if request.user.is_authenticated:
        return redirect("myapp:admin_view")
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("myapp:admin_view")
        return render(request, "login.html", {"error": "Invalid username or password."})
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("myapp:login")


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        id_number = request.POST.get("id_number")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        photo_data = request.POST.get("photo_data")

        if password != confirm_password:
            return render(request, "register.html", {"error": "Passwords do not match."})
        if User.objects.filter(username=username).exists():
            return render(request, "register.html", {"error": "Username already exists."})

        photo_file = None
        if photo_data and "base64," in photo_data:
            try:
                format, imgstr = photo_data.split(";base64,")
                img = Image.open(BytesIO(base64.b64decode(imgstr))).convert("RGB")
                buff = BytesIO()
                img.save(buff, format="JPEG")
                photo_file = ContentFile(buff.getvalue(), name=f"{username}.jpg")
            except Exception:
                pass

        user = User.objects.create_user(username=username, password=password)
        AdminProfile.objects.create(user=user, photo=photo_file, id_number=id_number)
        messages.success(request, "Registration successful. Please log in.")
        return redirect("myapp:login")

    return render(request, "register.html")


# ── Admin Dashboard ──
@login_required(login_url="myapp:login")
def admin_view(request):
    selected_batch = request.GET.get("batch")
    employees = Employee.objects.filter(batch=selected_batch) if selected_batch else Employee.objects.all()
    batches = Employee.objects.values_list("batch", flat=True).distinct()

    photo_url = None
    try:
        profile = AdminProfile.objects.get(user=request.user)
        if profile.photo:
            photo_url = profile.photo.url
    except AdminProfile.DoesNotExist:
        pass

    admin_profiles = AdminProfile.objects.select_related("user").all()

    return render(request, "admin_view.html", {
        "employees": employees,
        "batches": batches,
        "selected_batch": selected_batch,
        "admin": request.user,
        "photo_url": photo_url,
        "admin_profiles": admin_profiles,
    })


# ── Pre-Employment ──
@login_required(login_url='myapp:login')
def pre_employment_view(request):
    today = timezone.localdate()
    all_employees = PreEmployment.objects.all()
    grouped_employees = {1: [], 2: [], 3: [], 4: []}

    for emp in all_employees:
        if emp.last_attendance_date != today:
            emp.attendance = False
            emp.last_attendance_date = today
            emp.save(update_fields=['attendance', 'last_attendance_date'])

        days_since = (today - emp.date_registered).days

        if days_since == 0:
            grouped_employees[1].append(emp)
        elif days_since == 1:
            grouped_employees[2].append(emp)
        elif days_since == 2:
            grouped_employees[3].append(emp)
        elif days_since == 3:
            grouped_employees[4].append(emp)

        _recompute_pass_flags(emp)

    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url

    return render(request, 'pre_employment.html', {
        'grouped_employees': grouped_employees,
        'admin': request.user,
        'photo_url': photo_url,
    })


@login_required(login_url="myapp:login")
def masterlist_view(request):
    today = timezone.localdate()
    all_employees = PreEmployment.objects.all()
    masterlist_employees = [
        emp for emp in all_employees
        if (today - emp.date_registered).days >= 4
    ]

    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url

    return render(request, 'masterlist.html', {
        'masterlist_employees': masterlist_employees,
        'admin': request.user,
        'photo_url': photo_url,
    })


@login_required(login_url="myapp:login")
def license_view(request):
    licenses = LicenseRecord.objects.all()
    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url
    return render(request, "license_panel.html", {
        "licenses": licenses,
        "admin": request.user,
        "photo_url": photo_url,
    })


# ── Exam Edit/Delete ──
@login_required(login_url="myapp:login")
def edit_exam(request, employee_id, day):
    employee = get_object_or_404(PreEmployment, id=employee_id)

    if request.method == "POST":
        if day == 1:
            employee.part1_score = int(request.POST.get("part1_score") or 0)
            employee.part2_score = int(request.POST.get("part2_score") or 0)
            employee.part3_score = int(request.POST.get("part3_score") or 0)
        elif day == 2:
            employee.taping_score = int(request.POST.get("part1_score") or 0)
            employee.defect1_score = int(request.POST.get("part2_score") or 0)
            employee.assessment1_score = int(request.POST.get("part3_score") or 0)
        elif day == 3:
            employee.preassy_score = int(request.POST.get("part1_score") or 0)
            employee.defect2_score = int(request.POST.get("part2_score") or 0)
            employee.assessment2_score = int(request.POST.get("part3_score") or 0)
        elif day == 4:
            employee.qms_score = int(request.POST.get("qms_score") or 0)
            employee.basic5s_score = int(request.POST.get("basic5s_score") or 0)
            employee.isms_score = int(request.POST.get("isms_score") or 0)
            employee.safety_score = int(request.POST.get("safety_score") or 0)
            employee.ems_score = int(request.POST.get("ems_score") or 0)

        employee.save()
        _recompute_pass_flags(employee)
        messages.success(request, f"✅ Scores updated for {employee.name}.")
        return redirect("myapp:pre_employment")

    return redirect("myapp:pre_employment")


def delete_exam_view(request, pk):
    employee = get_object_or_404(PreEmployment, pk=pk)
    name = employee.name
    employee.delete()
    messages.success(request, f"🗑️ {name} has been removed.")
    return redirect("myapp:pre_employment")


# ── Register Employee ──
@login_required(login_url="myapp:login")
def register_employee_view(request):
    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url

    if request.method == "POST":
        name = request.POST.get("name")
        batch = request.POST.get("batch")
        photo = request.FILES.get("photo")

        if not (name and batch and photo):
            return render(request, "register_employee.html", {
                "error": "All fields are required.",
                "admin": request.user,
                "photo_url": photo_url,
            })

        try:
            img = Image.open(photo).convert("RGB")
            img_io = BytesIO()
            img.save(img_io, format="JPEG", quality=95)
            safe_name = os.path.splitext(os.path.basename(photo.name))[0]
            img_file = ContentFile(img_io.getvalue(), name=f"{safe_name}.jpg")
        except Exception as e:
            return render(request, "register_employee.html", {
                "error": f"Invalid photo: {e}",
                "admin": request.user,
                "photo_url": photo_url,
            })

        PreEmployment.objects.create(name=name, batch=batch, photo=img_file)
        messages.success(request, f"✅ Employee '{name}' registered successfully!")
        return redirect("myapp:register_employee")

    return render(request, "register_employee.html", {
        "admin": request.user,
        "photo_url": photo_url,
    })


# ── Admin Edit/Delete ──
@login_required(login_url="myapp:login")
def edit_admin(request, id):
    profile = get_object_or_404(AdminProfile, id=id)
    user = profile.user

    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url

    if request.method == "POST":
        form = AdminProfileForm(request.POST, request.FILES, instance=profile, user_instance=user)
        if form.is_valid():
            user.username = form.cleaned_data["username"]
            user.save()
            form.save()
            messages.success(request, f"✅ Admin profile updated.")
            return redirect("myapp:admin_view")
    else:
        form = AdminProfileForm(instance=profile, user_instance=user)

    return render(request, "edit_admin.html", {
        "form": form,
        "profile": profile,
        "admin": request.user,
        "photo_url": photo_url,
    })


@login_required(login_url="myapp:login")
def delete_admin(request, id):
    profile = get_object_or_404(AdminProfile, id=id)
    user = profile.user
    username = user.username
    profile.delete()
    user.delete()
    messages.success(request, f"🗑️ Admin '{username}' has been deleted.")
    return redirect("myapp:admin_view")


# ── Public Attendance (no login required) ──
def public_attendance_view(request):
    return render(request, "public_attendance.html")


# ── Attendance (admin only) ──
@login_required(login_url="myapp:login")
def attendance_view(request):
    photo_url = None
    if hasattr(request.user, 'adminprofile') and request.user.adminprofile.photo:
        photo_url = request.user.adminprofile.photo.url
    return render(request, "attendance.html", {
        "admin": request.user,
        "photo_url": photo_url,
    })


@csrf_exempt
def attendance_verify(request):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Invalid request"})

    if not FACE_RECOGNITION_AVAILABLE:
        return JsonResponse({"ok": False, "error": "Face recognition not installed."})

    try:
        data_url = request.POST.get("image")
        if not data_url:
            return JsonResponse({"ok": False, "error": "No image provided"})

        header, encoded = data_url.split(",", 1)
        img_data = base64.b64decode(encoded)
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            return JsonResponse({"ok": False, "error": "Invalid frame"})

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        webcam_encs = face_recognition.face_encodings(frame_rgb)
        if not webcam_encs:
            return JsonResponse({"ok": True, "matched": False, "message": "No face detected"})

        webcam_enc = webcam_encs[0]
        matches = []

        for emp in PreEmployment.objects.exclude(photo="").exclude(photo__isnull=True):
            try:
                if not emp.photo or not os.path.exists(emp.photo.path):
                    continue
                emp_img = Image.open(emp.photo.path).convert("RGB")
                emp_np = np.array(emp_img, dtype=np.uint8)
                emp_encs = face_recognition.face_encodings(emp_np)
                if not emp_encs:
                    continue
                distance = face_recognition.face_distance([emp_encs[0]], webcam_enc)[0]
                if distance <= FACE_MATCH_TOLERANCE:
                    matches.append((distance, emp))
            except Exception:
                continue

        if matches:
            matches.sort(key=lambda x: x[0])
            emp = matches[0][1]
            today = timezone.localdate()

            if emp.last_attendance_date != today:
                emp.attendance = False
                emp.last_attendance_date = today
                emp.save(update_fields=["attendance", "last_attendance_date"])

            if emp.attendance:
                return JsonResponse({
                    "ok": True, "matched": True, "name": emp.name,
                    "batch": emp.batch, "already": True,
                    "message": f"{emp.name} already marked attendance today."
                })

            emp.attendance = True
            emp.last_attendance_date = today
            emp.save(update_fields=["attendance", "last_attendance_date"])

            return JsonResponse({
                "ok": True, "matched": True, "name": emp.name,
                "batch": emp.batch, "already": False,
                "message": f"{emp.name} attendance recorded!"
            })

        return JsonResponse({"ok": True, "matched": False, "message": "No match found"})

    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)})


# ── Fix Photos Utility ──
@require_GET
def fix_photos(request):
    fixed = 0
    errors = []
    for emp in PreEmployment.objects.exclude(photo=""):
        try:
            img = Image.open(emp.photo.path).convert("RGB")
            buff = BytesIO()
            img.save(buff, format="JPEG", quality=95)
            safe_name = os.path.splitext(os.path.basename(emp.photo.name))[0]
            emp.photo.save(f"{safe_name}_fixed.jpg", ContentFile(buff.getvalue()), save=True)
            fixed += 1
        except Exception as e:
            errors.append(f"{emp.name}: {e}")
    return JsonResponse({"ok": True, "fixed": fixed, "errors": errors})
