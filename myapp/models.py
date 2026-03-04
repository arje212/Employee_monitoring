from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class TodoItem(models.Model):
    title = models.CharField(max_length=255)
    completed = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Employee(models.Model):
    name = models.CharField(max_length=255)
    batch = models.CharField(max_length=50)
    photo = models.ImageField(upload_to="employees/", null=True, blank=True)

    def __str__(self):
        return self.name


class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    id_number = models.CharField(max_length=50, blank=True, null=True)
    photo = models.ImageField(upload_to='admin_photos/', blank=True, null=True)

    def __str__(self):
        return self.user.username


class PreEmployment(models.Model):
    name = models.CharField(max_length=255)
    batch = models.CharField(max_length=50, default="N/A")
    date_registered = models.DateField(default=timezone.localdate)

    photo = models.ImageField(upload_to='employee_photos/', blank=True, null=True)
    attendance = models.BooleanField(default=False)
    last_attendance_date = models.DateField(default=timezone.localdate)

    # Day 1 scores
    part1_score = models.IntegerField(default=0)
    part2_score = models.IntegerField(default=0)
    part3_score = models.IntegerField(default=0)

    # Day 2 scores
    taping_score = models.IntegerField(default=0)
    defect1_score = models.IntegerField(default=0)
    assessment1_score = models.IntegerField(default=0)

    # Day 3 scores
    preassy_score = models.IntegerField(default=0)
    defect2_score = models.IntegerField(default=0)
    assessment2_score = models.IntegerField(default=0)

    # Day 4 scores
    qms_score = models.IntegerField(default=0)
    basic5s_score = models.IntegerField(default=0)
    isms_score = models.IntegerField(default=0)
    safety_score = models.IntegerField(default=0)
    ems_score = models.IntegerField(default=0)

    status = models.CharField(max_length=10, default='Pending')
    passed_exam = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    @property
    def day1_pass(self):
        return self.part1_score >= 12 and self.part2_score >= 6 and self.part3_score >= 12

    @property
    def day2_pass(self):
        return self.taping_score >= 12 and self.defect1_score >= 6 and self.assessment1_score >= 12

    @property
    def day3_pass(self):
        return self.preassy_score >= 12 and self.defect2_score >= 6 and self.assessment2_score >= 12

    @property
    def day4_pass(self):
        return (self.qms_score >= 6 and self.basic5s_score >= 6 and
                self.isms_score >= 6 and self.safety_score >= 6 and self.ems_score >= 6)

    @property
    def overall_status(self):
        return "Pass" if self.passed_exam else "Fail"


class LicenseRecord(models.Model):
    employee = models.ForeignKey("Employee", on_delete=models.CASCADE, null=True, blank=True)
    license_number = models.CharField(max_length=100, default="N/A")
    license_type = models.CharField(max_length=100, default="N/A")
    date_issued = models.DateField(default=timezone.now)
    expiry_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.employee} - {self.license_number}"
