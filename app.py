import os
from flask import Flask, jsonify, render_template, redirect, url_for, request, flash, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from models import db, Admin, Specialization, Department, Doctor, Patient, Appointments, DoctorWeeklySchedule, DoctorSpecialLeave, Treatment
from datetime import datetime, time as dtime
#Initializing the app
app=Flask(__name__)

#Adding the model database to main app
current_dir=os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI']="sqlite:///"+os.path.join(current_dir,"db.sqlite3")

#Initializing the database
db.init_app(app)

#Creating the database for first time
with app.app_context():
    db.create_all()
    app.secret_key="MAD_1_PROJECT"

@app.route('/',methods=['GET','POST'])
def home():
    return render_template("home.html")

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=="POST":
        user_email=request.form.get('email')
        user_pass=request.form.get('pwd')
        if Patient.query.filter_by(patient_email=user_email, patient_pass=user_pass).first():
            session['patient_email']=user_email
            return redirect('/user_home')
    return render_template("login.html")

@app.route('/logout',methods=['GET','POST'])
def logout():
    session.clear()
    return redirect('/login')

@app.route('/user_home',methods=['GET','POST'])
def user_home():
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect("/login")
    user_id=Patient.query.filter_by(patient_email=patient_email).first().user_id
    appts=Appointments.query.filter_by(patient_id=user_id,status="Booked").all()
    depts=Department.query.all()
    return render_template("user_home.html",depts=depts,appts=appts)

@app.route('/user/department/<int:dept_id>',methods=['GET','POST'])
def department(dept_id):
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    dept=Department.query.filter_by(dept_id=dept_id).first()
    doctors=Doctor.query.filter_by(dept_id=dept_id,status="Registered").all()
    return render_template('user_dept.html',dept=dept,doctors=doctors)

WEEKDAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

@app.route('/user/department/<int:dept_id>/doctor-book/<int:doctor_id>',methods=['GET','POST'])
def book(dept_id,doctor_id):
    patient_email = session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    patient = Patient.query.filter_by(patient_email=patient_email).first()
    if not patient:
        return redirect('/login')

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()
    if not doctor:
        return render_template('error.html', error="Doctor not found")

    schedules = DoctorWeeklySchedule.query.filter_by(doctor_id=doctor_id).all()

    available_slots = {d: [] for d in WEEKDAYS}
    for s in schedules:
        day = s.day_of_week
        slot_time_str = s.opening_time.strftime("%H:%M")
        allowed = s.total_appointments_allowed
        matching = Appointments.query.filter_by(doctor_id=doctor_id, time=s.opening_time, status="Booked").all()
        current_count = 0
        for m in matching:
            if m.date and isinstance(m.date, datetime):
                appt_weekday = WEEKDAYS[m.date.weekday()]
                if appt_weekday == day:
                    current_count += 1

        if current_count < allowed:
            available_slots[day].append({
                "time": slot_time_str,
                "allowed": allowed,
                "current": current_count
            })

    error = None
    success = None
    if request.method == 'POST':
        selected_day = request.form.get('day')
        selected_time = request.form.get('time')

        if not selected_day or not selected_time:
            error = "Please choose day and slot."
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

        try:
            selected_time_obj = datetime.strptime(selected_time, "%H:%M").time()
        except Exception:
            error = "Invalid time format."
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

        schedule_row = DoctorWeeklySchedule.query.filter_by(
            doctor_id=doctor_id,
            day_of_week=selected_day,
            opening_time=selected_time_obj
        ).first()

        if not schedule_row:
            error = "Selected slot not valid for this doctor."
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

        matching = Appointments.query.filter_by(doctor_id=doctor_id, time=selected_time_obj, status="Booked").all()
        current_count = 0
        for m in matching:
            if m.date and isinstance(m.date, datetime):
                appt_weekday = WEEKDAYS[m.date.weekday()]
                if appt_weekday == selected_day:
                    current_count += 1

        if current_count >= schedule_row.total_appointments_allowed:
            error = "Selected slot is now full. Please pick another slot."
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

        token_no = current_count + 1
        try:
            new_appt = Appointments(
                token_no = token_no,
                doctor_id = doctor_id,
                patient_id = patient.user_id,
                date = datetime.now(),
                time = selected_time_obj,
                status = "Booked",
                remarks = None
            )
            db.session.add(new_appt)
            db.session.commit()
            success = f"Appointment booked for {selected_day} at {selected_time}. Your token is {token_no}."
            schedules = DoctorWeeklySchedule.query.filter_by(doctor_id=doctor_id).all()
            available_slots = {d: [] for d in WEEKDAYS}
            for s in schedules:
                day = s.day_of_week
                slot_time_str = s.opening_time.strftime("%H:%M")
                allowed = s.total_appointments_allowed
                matching = Appointments.query.filter_by(doctor_id=doctor_id, time=s.opening_time, status="Booked").all()
                current = 0
                for m in matching:
                    if m.date and isinstance(m.date, datetime):
                        if WEEKDAYS[m.date.weekday()] == day:
                            current += 1
                if current < allowed:
                    available_slots[day].append({
                        "time": slot_time_str,
                        "allowed": allowed,
                        "current": current
                    })
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)
        except Exception as e:
            db.session.rollback()
            error = f"Booking failed: {str(e)}"
            return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

    return render_template('book.html', doctor=doctor, available_slots=available_slots, error=error, success=success)

@app.route('/user/department/<int:dept_id>/doctor-view/<int:doctor_id>',methods=['GET','POST'])
def view(dept_id,doctor_id):
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    doctor=Doctor.query.filter_by(doctor_id=doctor_id).first()
    return render_template('user_doctor_view.html',doctor=doctor)


@app.route('/user/cancel/<int:app_id>',methods=['GET','POST'])
def cancel(app_id):
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    appt = Appointments.query.get(app_id)
    try:
        appt.status = "Cancelled by Patient"
        db.session.commit()
        return redirect('/user_home')
    except Exception as e:
        db.session.rollback()
        print("Error cancelling appointment:", e)
        return render_template('error.html', error="Could not cancel appointment. Try again later.", redirect_url="/user_home")
    

@app.route('/user/history',methods=['GET','POST'])
def history():
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    patient_id=Patient.query.filter_by(patient_email=patient_email).first().user_id
    appointments=Appointments.query.filter_by(patient_id=patient_id).all()
    return render_template('user_history.html',appointments=appointments)

@app.route('/appointment/<int:app_id>/report',methods=['GET','POST'])
def report(app_id):
    patient_email=session.get('patient_email')
    admin_id=session.get('admin_id')
    doctor_email=session.get('doctor_email')
    if patient_email:
        redirect_url='/user/history'
    elif admin_id:
        redirect_url='/admin_home'
    elif doctor_email:
        redirect_url='/doctor_home'
    else:
        return redirect('/login')
    treatment=Treatment.query.filter_by(app_id=app_id).first()
    return render_template('app_report.html',treatment=treatment,redirect_url=redirect_url)

@app.route('/user/edit',methods=['GET','POST'])
def user_edit():
    patient_email=session.get('patient_email')
    if not patient_email:
        return redirect('/login')
    patient_id=Patient.query.filter_by(patient_email=patient_email).first().user_id
    patient=Patient.query.get(patient_id)
    if request.method=="POST":
        try:
            patient.patient_name=request.form.get('name')
            patient.patient_pass=request.form.get('pwd')
            dob=request.form.get('dob')
            dob = datetime.strptime(dob, "%Y-%m-%d").date()
            patient.patient_dob=dob
            patient.patient_mb_no=int(request.form.get('mb'))
            patient.address=request.form.get('address')
            patient.gender=request.form.get('gender')
            patient.blood_group=request.form.get('blood_group')
            db.session.commit()
            return redirect('/user_home')
        except Exception as e:
            return render_template("error.html",error="Invalid/No value passed in any column", redirect_url="/patient_home")
    return render_template('user_edit.html',patient=patient)

@app.route('/login/doctor',methods=['GET','POST'])
def doctor_login():
    if request.method=="POST":
        doctor_email=request.form.get('email')
        doctor_pass=request.form.get('password')
        if Doctor.query.filter_by(doctor_email=doctor_email, doctor_pass=doctor_pass).first():
            session['doctor_email']=doctor_email
            return redirect('/doctor_home')
        else:
            return render_template('error.html',error="Wrong email id or password",redirect_url='/login/doctor')
    return render_template("doctor-login.html")



@app.route('/doctor_home',methods=['GET','POST'])
def doctor_home():
    doctor_email=session.get('doctor_email')
    if not doctor_email:
        return redirect("/login")
    doctor_id=Doctor.query.filter_by(doctor_email=doctor_email).first().doctor_id
    appts=Appointments.query.filter_by(doctor_id=doctor_id,status="Booked").all()
    patients={}
    for app in appts:
        patient_id=app.patient_id
        patient_name=Patient.query.filter_by(user_id=patient_id).first().patient_name
        patients[patient_id]=patient_name
    return render_template("doctor_home.html",appts=appts,patients=patients)

@app.route('/doctor/patient-history/<int:user_id>',methods=['GET','POST'])
def patient_history(user_id):
    doctor_email=session.get('doctor_email')
    redirect_url='/doctor_home'
    if not doctor_email:
        return redirect("/login")
    apps=Appointments.query.filter_by(patient_id=user_id).all()
    return render_template("patient_history.html",apps=apps,redirect_url=redirect_url)

@app.route('/doctor/edit/hours',methods=['GET','POST'])
def edit_hours():
    doctor_email=session.get('doctor_email')
    if not doctor_email:
        return redirect("/login")
    doctor=Doctor.query.filter_by(doctor_email=doctor_email).first()
    slot1_open = dtime(hour=8, minute=0)
    slot1_close = dtime(hour=12, minute=0)
    slot2_open = dtime(hour=14, minute=0)
    slot2_close = dtime(hour=17, minute=0)

    days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

    if request.method == "POST":
        try:
            DoctorWeeklySchedule.query.filter_by(doctor_id=doctor.doctor_id).delete()
            db.session.flush()

            for day in days:
                if request.form.get(f"{day}_slot1"):
                    total_raw = request.form.get(f"{day}_slot1_total") or "0"
                    try:
                        total = int(total_raw)
                    except:
                        total = 0
                    if total > 0:
                        db.session.add(DoctorWeeklySchedule(
                            doctor_id = doctor.doctor_id,
                            day_of_week = day,
                            opening_time = slot1_open,
                            closing_time = slot1_close,
                            total_appointments_allowed = total
                        ))

                if request.form.get(f"{day}_slot2"):
                    total_raw2 = request.form.get(f"{day}_slot2_total") or "0"
                    try:
                        total2 = int(total_raw2)
                    except:
                        total2 = 0
                    if total2 > 0:
                        db.session.add(DoctorWeeklySchedule(
                            doctor_id = doctor.doctor_id,
                            day_of_week = day,
                            opening_time = slot2_open,
                            closing_time = slot2_close,
                            total_appointments_allowed = total2
                        ))

            db.session.commit()
            flash("Weekly schedule updated.", "success")
            return redirect("/doctor_home")
        except Exception as e:
            db.session.rollback()
            print("Error updating doctor hours:", e)
            return render_template("error.html",error="Failed to update data. Enter valid values or try again later",redirect_url="/doctor_home")

    schedules = DoctorWeeklySchedule.query.filter_by(doctor_id=doctor.doctor_id).all()
    schedule_map = {}
    for s in schedules:
        if s.opening_time == slot1_open and s.closing_time == slot1_close:
            schedule_map[f"{s.day_of_week}_slot1"] = s.total_appointments_allowed
        elif s.opening_time == slot2_open and s.closing_time == slot2_close:
            schedule_map[f"{s.day_of_week}_slot2"] = s.total_appointments_allowed

    return render_template("doctor_hours_edit.html", doctor=doctor, schedule_map=schedule_map)

@app.route('/doctor/appointment/done/<int:app_id>',methods=['GET','POST'])
def app_done(app_id):
    doctor_email=session.get('doctor_email')
    if not doctor_email:
        return redirect("/login")
    app=Appointments.query.get(app_id)
    try:
        app.status = "Completed"
        db.session.commit()
        return redirect('/doctor_home')
    except Exception as e:
        db.session.rollback()
        print("Error cancelling appointment:", e)
        return render_template('error.html', error="Could not cancel appointment. Try again later.", redirect_url="/doctor_home")

@app.route('/doctor/appointment/update/<int:app_id>',methods=['GET','POST'])
def app_update(app_id):
    if request.method=="POST":
        diagnosis=request.form.get('diagnosis')
        prescription=request.form.get('prescription')
        lab_test=request.form.get('lab_test') or 'None'
        remarks=request.form.get('remarks') or 'None'
        doa=datetime.now()
        app=Appointments.query.get(app_id)
        if app:
            app.date=doa
        else:
            print("app is empty")
        treatment=Treatment(
            app_id=app_id,
            diagnosis=diagnosis,
            prescription=prescription,
            lab_test=lab_test,
            remarks=remarks
        )
        db.session.add(treatment)
        db.session.commit()
        print("updated")
        return redirect('/doctor_home')
    return render_template('doctor_appointment_update.html',app_id=app_id)

@app.route('/doctor/appointment/cancel/<int:app_id>',methods=['GET','POST'])
def app_cancel(app_id):
    doctor_email=session.get('doctor_email')
    if not doctor_email:
        return redirect("/login")
    app=Appointments.query.get(app_id)
    try:
        app.status = "Cancelled by doctor"
        db.session.commit()
        return redirect('/doctor_home')
    except Exception as e:
        db.session.rollback()
        print("Error cancelling appointment:", e)
        return render_template('error.html', error="Could not cancel appointment. Try again later.", redirect_url="/doctor_home")

@app.route('/doctor/edit-hours',methods=['GET','POST'])
    

@app.route('/login/admin',methods=['GET','POST'])
def admin_login():
    if request.method=="POST":
        admin_id=request.form.get('id')
        admin_pass=request.form.get('password')
        if Admin.query.filter_by(admin_id=admin_id, admin_pass=admin_pass).first():
            session['admin_id']=admin_id
            return redirect('/admin_home')
        else:
            return render_template('home.html')
    return render_template("admin-login.html")

@app.route('/admin_home',methods=['GET','POST'])
def admin():
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    total_appointment=Appointments.query.count()
    total_patient=Patient.query.count()
    total_doctors=Doctor.query.count()
    total_department=Department.query.count()
    pending_appointment=Appointments.query.filter_by(status="Booked").count()
    data=[total_appointment,total_department,pending_appointment,total_doctors,total_patient]
    return render_template('admin.html',data=data)

@app.route('/admin/doctor',methods=['GET','POST'])
def admin_doctor():
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    doctors = Doctor.query.all()
    return render_template('admin-doctor.html',doctors=doctors)

@app.route('/admin/doctor/edit/<int:doctor_id>',methods=['GET','POST'])
def doctor_edit(doctor_id):
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first_or_404()
    specializations = Specialization.query.order_by(Specialization.spec_name).all()
    departments = Department.query.order_by(Department.dept_name).all()

    if request.method == "POST":
        try:
            name = request.form.get('name', '').strip()
            pwd = request.form.get('pwd', '').strip()
            qualification = request.form.get('qualification', '').strip()
            spec = request.form.get('spec')
            dept = request.form.get('dept')
            fees = request.form.get('fees')
            exp = request.form.get('exp')
            dob = request.form.get('dob')
            mb = request.form.get('mb')
            email = request.form.get('email', '').strip()
            address = request.form.get('address', '').strip()
            gender = request.form.get('gender', '').strip()
            desc = request.form.get('desc', '').strip()

            if name:
                doctor.doctor_name = name
            if pwd:
                doctor.doctor_pass = pwd
            doctor.qualification = qualification or doctor.qualification

            if spec:
                try:
                    doctor.doctor_spec = int(spec)
                except ValueError:
                    s = Specialization.query.filter_by(spec_name=spec).first()
                    if s:
                        doctor.doctor_spec = s.spec_id

            if dept:
                try:
                    doctor.dept_id = int(dept)
                except ValueError:
                    d = Department.query.filter_by(dept_name=dept).first()
                    if d:
                        doctor.dept_id = d.dept_id

            if fees:
                doctor.consultation_fee = int(fees)
            if exp:
                doctor.experience = int(exp)

            if dob:
                try:
                    doctor.doctor_dob = datetime.strptime(dob, '%Y-%m-%d').date()
                except ValueError:
                    pass

            if mb:
                try:
                    mb_clean = ''.join(ch for ch in mb if ch.isdigit())
                    doctor.doctor_mb_no = int(mb_clean)
                except ValueError:
                    pass

            doctor.doctor_email = email or doctor.doctor_email
            doctor.address = address or doctor.address
            doctor.gender = gender or doctor.gender
            doctor.doctor_desc = desc or doctor.doctor_desc

            db.session.commit()
            return redirect('/admin/doctor')
        except Exception as e:
            db.session.rollback()
            print(e)
            return render_template("error.html",error="Wrong inputs or try later",redirect_url="/admin_home")

    return render_template(
        'doctor_edit.html',
        doctor=doctor,
        specializations=specializations,
        departments=departments
    )

@app.route('/admin/doctor/blacklist/<int:doctor_id>',methods=['GET','POST'])
def blacklist(doctor_id):
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    doctor=Doctor.query.get(doctor_id)
    try:
        doctor.status = "Blacklisted"
        db.session.commit()
        return redirect('/admin_home')
    except Exception as e:
        db.session.rollback()
        print("Error cancelling appointment:", e)
        return render_template('error.html', error="Could not cancel appointment. Try again later.",redirect_url="/admin_home")
    

@app.route('/admin/doctor/view/<int:doctor_id>',methods=['GET','POST'])
def admin_doctor_view(doctor_id):
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    doctor=Doctor.query.filter_by(doctor_id=doctor_id).first()
    return render_template('admin_doctor_view.html',doctor=doctor)

@app.route('/admin/doctor/add',methods=['GET','POST'])
def doctor_add():
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    if request.method == 'GET':
        specializations = Specialization.query.all()
        departments = Department.query.all()
        return render_template('doctor_add.html', specializations=specializations, departments=departments)
    if request.method=="POST":
        name=request.form.get('name')
        password=request.form.get('pwd')
        qualification=request.form.get('qualification')
        spec=request.form.get('spec')
        dept=request.form.get('dept')
        fees=request.form.get('fees')
        desc=request.form.get('desc')
        dob=request.form.get('dob')
        dob = datetime.strptime(dob, "%Y-%m-%d").date()
        email=request.form.get('email')
        mb=int(request.form.get('mb'))
        exp=int(request.form.get('exp'))
        address=request.form.get('address')
        gender=request.form.get('gender')
        dept_id=Department.query.filter_by(dept_name=dept).first().dept_id
        spec_id=Specialization.query.filter_by(spec_name=spec).first().spec_id
        if Doctor.query.filter_by(doctor_mb_no=mb).first():
            return render_template('error.html', error="User already exists")
        try:
            new_doctor=Doctor(
                doctor_name=name,
                doctor_dob=dob,
                doctor_desc=desc,
                doctor_spec=spec_id,
                dept_id=dept_id,
                doctor_mb_no=mb,
                doctor_email=email,
                doctor_pass=password,
                address=address,
                gender=gender,
                experience=exp,
                qualification=qualification,
                consultation_fee=fees
            )
            db.session.add(new_doctor)
            db.session.commit()
            days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            slot1_open = dtime(hour=8, minute=0)
            slot1_close = dtime(hour=12, minute=0)
            slot2_open = dtime(hour=14, minute=0)
            slot2_close = dtime(hour=17, minute=0)

            for day in days:
                if request.form.get(f"{day}_slot1"):
                    total1 = request.form.get(f"{day}_slot1_total") or "0"
                    try:
                        total1_int = int(total1)
                    except:
                        total1_int = 0
                    if total1_int > 0:
                        sched = DoctorWeeklySchedule(
                            doctor_id = new_doctor.doctor_id,
                            day_of_week = day,
                            opening_time = slot1_open,
                            closing_time = slot1_close,
                            total_appointments_allowed = total1_int
                        )
                        db.session.add(sched)

                if request.form.get(f"{day}_slot2"):
                    total2 = request.form.get(f"{day}_slot2_total") or "0"
                    try:
                        total2_int = int(total2)
                    except:
                        total2_int = 0
                    if total2_int > 0:
                        sched = DoctorWeeklySchedule(
                            doctor_id = new_doctor.doctor_id,
                            day_of_week = day,
                            opening_time = slot2_open,
                            closing_time = slot2_close,
                            total_appointments_allowed = total2_int
                        )
                        db.session.add(sched)
                db.session.commit()
        except Exception as e:
            print("Error Occured", e)
        return redirect('/admin_home')
    return render_template('doctor_add.html')

@app.route('/admin/appointments',methods=['GET','POST'])
def appointments():
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    apps=Appointments.query.all()
    return render_template("admin-appointment.html",apps=apps)
@app.route('/admin/patients',methods=['GET','POST'])
def patients():
    admin_id=session.get('admin_id')
    if not admin_id:
        return redirect("/login/admin")
    patients=Patient.query.all()
    return render_template("admin-patient.html",patients=patients)
@app.route('/admin/patient/view/<int:user_id>')
def admin_patient_view(user_id):
    admin_id=session.get('admin_id')
    redirect_url='/admin/patients'
    if not admin_id:
        return redirect("/login/admin")
    apps=Appointments.query.filter_by(patient_id=user_id).all()
    return render_template("patient_history.html",apps=apps,redirect_url=redirect_url)

@app.route('/register',methods=['GET','POST'])
def new_user():
    if request.method=="POST":
        name=request.form.get('name')
        password=request.form.get('pwd')
        dob=request.form.get('dob')
        dob = datetime.strptime(dob, "%Y-%m-%d").date()
        mb=request.form.get('mb')
        email=request.form.get('email')
        gender=request.form.get('gender')
        address=request.form.get('address')
        if Patient.query.filter_by(patient_mb_no=mb).first():
            return render_template('error.html', error="User already exists")
        try:
            new_patient=Patient(
                patient_name=name,
                patient_dob=dob,
                patient_mb_no=int(mb),
                patient_email=email,
                patient_pass=password,
                address=address,
                gender=gender
            )
            db.session.add(new_patient)
            db.session.commit()
        except Exception as e:
            print("Error Occured", e)
            return render_template("error.html",error="Seems to be wrong input. Please enter correct values or try again later", redirect_url='/login')
        return redirect("/login")
    return render_template("patient_reg.html")

def create_admin():
    if_exists=Admin.query.first()
    if not if_exists:
        admin=Admin(admin_id="001",admin_name="Harsh Bhaskar",admin_pass="abcd@1")
        db.session.add(admin)
        db.session.commit()
        print("Admin added successfully")
    else:
        print("Admin is already created.")

def create_user():
    if_exists=Patient.query.first()
    if not if_exists:
        patient=Patient(
            patient_name="Harsh Bhaskar",
            patient_mb_no=8003587371,
            patient_dob=datetime.strptime("2007-10-05","%Y-%m-%d").date(),
            patient_email="hb@gmail.com",
            patient_pass="Harsh@051007",
            address="Rajasthan",
            gender="Male"
        )
        db.session.add(patient)
        db.session.commit()
        print("Patient added successfully")
    else:
        print("Patient is already created.")

def create_doctor():
    if_exists=Doctor.query.first()
    if not if_exists:
        doctor=Doctor(
            doctor_name="Harsh Bhaskar",
            doctor_mb_no=8003587371,
            dept_id=1,
            doctor_dob=datetime.strptime("2007-10-05","%Y-%m-%d").date(),
            doctor_pass="Harsh@051007",
            address="Rajasthan",
            gender="Male",
            qualification="MBBS"
        )
        db.session.add(doctor)
        db.session.commit()
        print("Doctor added successfully")
    else:
        print("Doctor is already created.")

def create_department():
    if_exists=Department.query.first()
    if not if_exists:
        dept_1=Department(dept_name="Oncology",dept_detail="This is the department of Oncology")
        dept_2=Department(dept_name="Cardiology",dept_detail="This is the department of Cardiology")
        dept_3=Department(dept_name="General",dept_detail="This is the department of General OPD")
        db.session.add(dept_1)
        db.session.add(dept_2)
        db.session.add(dept_3)
        db.session.commit()
        print("Department added successfully")
    else:
        print("Department is already created.")

def create_specialization():
    if_exists=Specialization.query.first()
    if not if_exists:
        spec_1=Specialization(spec_name="Oncology",spec_detail="This is the department of Oncology")
        spec_2=Specialization(spec_name="Cardiology",spec_detail="This is the department of Cardiology")
        spec_3=Specialization(spec_name="General",spec_detail="This is the department of General OPD")
        db.session.add(spec_1)
        db.session.add(spec_2)
        db.session.add(spec_3)
        db.session.commit()
        print("Specialization added successfully")
    else:
        print("Specialization is already created.")


#Running the app
if __name__=="__main__":
    with app.app_context():
        create_admin()
        create_department()
        create_specialization()
        create_doctor()
        create_user()
    app.run(debug=True)