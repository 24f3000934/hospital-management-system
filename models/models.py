from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from datetime import date,datetime

class Base(DeclarativeBase):
    pass

db=SQLAlchemy(model_class=Base)


class Specialization(db.Model):
    __tablename__="specialization"
    spec_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    spec_name=db.Column(db.String,nullable=False)
    spec_detail=db.Column(db.String)
    doctors_registered=db.Column(db.Integer,default=0)

class Department(db.Model):
    __tablename__="department"
    dept_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    dept_name=db.Column(db.String,nullable=False)
    dept_detail=db.Column(db.String)
    doctors_registered=db.Column(db.Integer,default=0)

class Doctor(db.Model):
    __tablename__="doctors"
    doctor_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    doctor_name=db.Column(db.String,nullable=False)
    doctor_desc=db.Column(db.String)
    doctor_spec=db.Column(db.Integer,db.ForeignKey(Specialization.spec_id))
    dept_id=db.Column(db.Integer,db.ForeignKey(Department.dept_id))
    doctor_dob=db.Column(db.Date)
    doctor_mb_no=db.Column(db.BigInteger,nullable=False)
    doctor_email=db.Column(db.String)
    doctor_pass=db.Column(db.String,nullable=False)
    status=db.Column(db.String,nullable=False,default="Registered")
    date_of_joining=db.Column(db.Date,nullable=False,default=date.today)
    date_of_registration=db.Column(db.Date,nullable=False,default=date.today)
    experience=db.Column(db.Integer,nullable=False,default=0)
    consultation_fee=db.Column(db.Integer)
    qualification=db.Column(db.String,nullable=False)
    gender=db.Column(db.String,nullable=False)
    address=db.Column(db.String,nullable=False)
    last_login=db.Column(db.DateTime)

class Patient(db.Model):
    __tablename__="patients"
    user_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    patient_name=db.Column(db.String,nullable=False)
    patient_pre_descp=db.Column(db.String)
    patient_dob=db.Column(db.Date)
    patient_mb_no=db.Column(db.BigInteger,nullable=False)
    patient_email=db.Column(db.String)
    patient_pass=db.Column(db.String,nullable=False)
    status=db.Column(db.String,nullable=False,default="Registered")
    date_of_registration=db.Column(db.Date,nullable=False,default=date.today)
    address=db.Column(db.String,nullable=False)
    gender=db.Column(db.String,nullable=False)
    blood_group=db.Column(db.String)
    last_login=db.Column(db.DateTime)

class Appointments(db.Model):
    __tablename__="appointments"
    app_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    token_no=db.Column(db.Integer,nullable=False)
    doctor_id=db.Column(db.Integer,db.ForeignKey(Doctor.doctor_id),nullable=False)
    patient_id=db.Column(db.Integer,db.ForeignKey(Patient.user_id),nullable=False)
    date=db.Column(db.DateTime,nullable=False)
    time=db.Column(db.Time,nullable=False)
    status=db.Column(db.String,nullable=False,default="Booked")
    remarks=db.Column(db.String)
    booking_timestamp=db.Column(db.DateTime,default=datetime.now)

class Admin(db.Model):
    __tablename__="admin"
    admin_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    admin_name=db.Column(db.String,nullable=False)
    admin_pass=db.Column(db.String,nullable=False)

class DoctorWeeklySchedule(db.Model):
    __tablename__="doctor_weekly_schedule"
    schedule_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    doctor_id=db.Column(db.Integer,db.ForeignKey(Doctor.doctor_id),nullable=False)
    day_of_week=db.Column(db.String,nullable=False)
    opening_time=db.Column(db.Time,nullable=False)
    closing_time=db.Column(db.Time,nullable=False)
    total_appointments_allowed=db.Column(db.Integer,nullable=False)

class DoctorSpecialLeave(db.Model):
    __tablename__="doctor_special_leave"
    leave_id=db.Column(db.Integer,autoincrement=True,primary_key=True)
    doctor_id=db.Column(db.Integer,db.ForeignKey(Doctor.doctor_id))
    leave_date=db.Column(db.Date)
    leave_reason=db.Column(db.String)

class Treatment(db.Model):
    __tablename__="treatment"
    app_id=db.Column(db.Integer,db.ForeignKey(Appointments.app_id),primary_key=True)
    diagnosis=db.Column(db.String,nullable=False)
    prescription=db.Column(db.String,nullable=False)
    lab_test=db.Column(db.String)
    remarks=db.Column(db.String)