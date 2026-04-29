import json
import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from emhana.models import Patient, Doctor, Appointment
from django.utils.dateparse import parse_datetime


class Command(BaseCommand):
    help = 'Импортирует тестовые данные из JSON файла'

    def add_arguments(self, parser):
        parser.add_argument('json_file', type=str, help='Путь к JSON файлу')

    def handle(self, *args, **kwargs):
        json_file = kwargs['json_file']

        if not os.path.exists(json_file):
            self.stdout.write(self.style.ERROR(f'Файл {json_file} не найден!'))
            return

        with open(json_file, 'r', encoding='utf-8') as file:
            data = json.load(file)

        # Импорт пациентов
        patients_count = 0
        for p_data in data.get('patients', []):
            _, created = Patient.objects.get_or_create(
                iin=p_data['iin'],
                defaults={'full_name': p_data['full_name'], 'phone': p_data['phone']}
            )
            if created:
                patients_count += 1
        self.stdout.write(self.style.SUCCESS(f'Пациентов добавлено: {patients_count}'))

        # Импорт врачей
        doctors_count = 0
        for d_data in data.get('doctors', []):
            user, created = User.objects.get_or_create(username=d_data['username'])
            if created:
                user.set_password(d_data['password'])
                user.first_name = d_data['first_name']
                user.last_name = d_data['last_name']
                user.save()
                doctors_count += 1
            Doctor.objects.get_or_create(user=user, defaults={'specialty': d_data['specialty']})
        self.stdout.write(self.style.SUCCESS(f'Врачей добавлено: {doctors_count}'))

        # Импорт приемов
        appointments_count = 0
        for a_data in data.get('appointments', []):
            try:
                patient = Patient.objects.get(iin=a_data['patient_iin'])
                doctor = Doctor.objects.get(user__username=a_data['doctor_username'])
                _, created = Appointment.objects.get_or_create(
                    patient=patient,
                    doctor=doctor,
                    date_time=parse_datetime(a_data['date_time']),
                    defaults={'status': a_data['status'], 'notes': a_data['notes']}
                )
                if created:
                    appointments_count += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Ошибка: {e}"))

        self.stdout.write(self.style.SUCCESS(f'Приемов добавлено: {appointments_count}'))
        self.stdout.write(self.style.SUCCESS('✅ Импорт успешно завершен!'))
