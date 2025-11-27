# student/views.py

from django.shortcuts import render, redirect, get_object_or_404
from teacher.models import *
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from datetime import timedelta
import json


def student_home(request):
    if request.method == "POST":
        test_id = request.POST.get("test_id", "").strip()
        
        # Validate test_id
        if not test_id or len(test_id) != 6 or not test_id.isdigit():
            return render(request, 'student/home.html', {
                'error': 'Test ID 6 raqamdan iborat bo\'lishi kerak!'
            })
        
        # Redirect to test page with test_id in URL
        return redirect('student_test', test_id=test_id)
    
    return render(request, 'student/home.html')


def student_test(request, test_id):
    """
    Access test via URL: /student/123456/
    Student authentication will be handled by Telegram bot
    """
    
    try:
        group = TestGroup.objects.get(test_id=test_id)
    except TestGroup.DoesNotExist:
        return HttpResponse("Bunday test mavjud emas")
    
    # ✅ Check if time_toggle is ON - must be enabled to access
    if not group.time_toogle:
        return HttpResponse("Test hozircha yopiq. Test ochilishi uchun o'qituvchingizga murojaat qiling.")
    
    # ✅ Check time validity ONLY if toggle is ON
    if group.time_toogle:
        # Check if times are set
        if not group.test_start_time or not group.test_end_time:
            return HttpResponse("Test vaqti hali belgilanmagan")
        
        current_time = timezone.now()
        
        # Check if test hasn't started yet
        if current_time < group.test_start_time:
            time_str = group.test_start_time.strftime('%H:%M, %d-%m-%Y')
            return HttpResponse(f"Test {time_str} da boshlanadi")
        
        # Check if test has ended
        if current_time > group.test_end_time:
            return HttpResponse("Test vaqti tugadi")
    
    # ✅ Get student info from session (set by Telegram bot)
    student_name = request.session.get('student_name')
    student_id = request.session.get('student_id')  # Telegram user ID
    
    # ✅ If no student info in session, require authentication
    if not student_name:
        return HttpResponse("""
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {
                        font-family: Arial, sans-serif;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        height: 100vh;
                        margin: 0;
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        text-align: center;
                        padding: 20px;
                    }
                    .container {
                        background: rgba(255, 255, 255, 0.1);
                        padding: 40px;
                        border-radius: 20px;
                        backdrop-filter: blur(10px);
                        max-width: 500px;
                    }
                    h1 { font-size: 32px; margin-bottom: 20px; }
                    p { font-size: 18px; line-height: 1.6; }
                    .icon { font-size: 64px; margin-bottom: 20px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="icon">🔒</div>
                    <h1>Kirish taqiqlangan</h1>
                    <p>Testga kirish uchun avval Telegram bot orqali ro'yxatdan o'ting.</p>
                    <p style="margin-top: 20px; font-size: 16px; opacity: 0.8;">
                        Telegram botda /start buyrug'ini yuboring va testni boshlang.
                    </p>
                </div>
            </body>
            </html>
        """)
    
    # ✅ Check if student already has a submitted attempt
    existing_attempt = StudentTestAttempt.objects.filter(
        student_name=student_name,
        group=group,
        submitted=True
    ).first()
    
    if existing_attempt:
        return redirect('test_result', attempt_id=existing_attempt.id)
    
    # ✅ Create or get active attempt
    attempt, created = StudentTestAttempt.objects.get_or_create(
        student_name=student_name,
        group=group,
        submitted=False,
        defaults={
            'start_time': timezone.now(),
            'student_id': student_id  # Store Telegram ID
        }
    )
    
    # Calculate remaining time
    remaining_minutes = None
    if group.time_toogle and group.time:
        elapsed = (timezone.now() - attempt.start_time).total_seconds() / 60
        remaining_minutes = max(0, group.time - elapsed)
        
        if remaining_minutes <= 0:
            # Time's up - auto submit
            return redirect('submit_test', attempt_id=attempt.id)
    
    # Get tests
    tests = Test.objects.filter(group=group).order_by('number_of_test')
    
    return render(request, "student/test.html", {
        "group": group, 
        "tests": tests,
        "attempt": attempt,
        "remaining_minutes": remaining_minutes,
    })


def submit_test(request, attempt_id):
    """Submit test answers and calculate score"""
    
    try:
        attempt = StudentTestAttempt.objects.get(id=attempt_id)
    except StudentTestAttempt.DoesNotExist:
        return HttpResponse("Test topilmadi")
    
    # Check if already submitted
    if attempt.submitted:
        return redirect('test_result', attempt_id=attempt.id)
    
    # Only allow POST requests
    if request.method != 'POST':
        return HttpResponse("Faqat POST metodiga ruxsat berilgan. Testni to'g'ri topshiring.")
    
    # Get all tests for this group
    tests = Test.objects.filter(group=attempt.group).order_by('number_of_test')
    
    # Process each answer
    for test in tests:
        # Get answer from POST data
        answer_key = f'test_{test.id}'
        user_answer = request.POST.get(answer_key, '').strip()
        
        if not user_answer:
            # Skip empty answers
            continue
        
        is_correct = False
        selected_answer = None
        open_answer = None
        
        # Check if it's an open or closed question
        if test.open_option:
            # Open question
            open_answer = user_answer
            if test.true_open_answer:
                is_correct = open_answer.lower() == test.true_open_answer.lower()
        else:
            # Closed question (A, B, C, D, E)
            selected_answer = user_answer
            is_correct = selected_answer == test.answer
        
        # Save the answer
        StudentAnswer.objects.create(
            attempt=attempt,
            test=test,
            selected_answer=selected_answer,
            open_answer=open_answer,
            is_correct=is_correct
        )
    
    # Calculate final score
    all_answers = StudentAnswer.objects.filter(attempt=attempt)
    correct_count = all_answers.filter(is_correct=True).count()
    total_count = all_answers.count()
    
    if total_count > 0:
        attempt.score = (correct_count / total_count) * 100
    else:
        attempt.score = 0
    
    # Mark as submitted
    attempt.end_time = timezone.now()
    attempt.submitted = True
    attempt.save()
    
    # Redirect to results page
    return redirect('test_result', attempt_id=attempt.id)


def test_result(request, attempt_id):
    """Show test results to student"""
    try:
        attempt = StudentTestAttempt.objects.get(id=attempt_id)
    except StudentTestAttempt.DoesNotExist:
        return HttpResponse("Natija topilmadi")
    
    # Get all answers with test details
    answers = StudentAnswer.objects.filter(attempt=attempt).select_related('test').order_by('test__number_of_test')
    
    # Calculate statistics
    total_questions = answers.count()
    correct_count = answers.filter(is_correct=True).count()
    wrong_count = total_questions - correct_count
    
    # Determine grade
    score = attempt.score
    if score >= 90:
        grade = "A+"
        grade_class = "excellent"
    elif score >= 80:
        grade = "A"
        grade_class = "excellent"
    elif score >= 70:
        grade = "B+"
        grade_class = "good"
    elif score >= 60:
        grade = "B"
        grade_class = "good"
    elif score >= 50:
        grade = "C+"
        grade_class = "average"
    elif score >= 40:
        grade = "C"
        grade_class = "poor"
    else:
        grade = "NC"
        grade_class = "fail"
    
    # Calculate time taken
    time_taken = None
    if attempt.end_time and attempt.start_time:
        time_taken = (attempt.end_time - attempt.start_time).total_seconds() / 60  # in minutes
    
    context = {
        'attempt': attempt,
        'answers': answers,
        'total_questions': total_questions,
        'correct_count': correct_count,
        'wrong_count': wrong_count,
        'score': round(score, 1),
        'grade': grade,
        'grade_class': grade_class,
        'time_taken': round(time_taken, 1) if time_taken else None,
    }
    
    return render(request, 'student/test_result.html', context)


def check_time_remaining(request, attempt_id):
    """API endpoint to check remaining time"""
    try:
        attempt = StudentTestAttempt.objects.get(id=attempt_id)
    except StudentTestAttempt.DoesNotExist:
        return JsonResponse({'error': 'Attempt not found'}, status=404)
    
    group = attempt.group
    
    if not group.time_toogle or not group.time:
        return JsonResponse({'unlimited': True})
    
    elapsed = (timezone.now() - attempt.start_time).total_seconds()
    remaining = max(0, (group.time * 60) - elapsed)
    
    return JsonResponse({
        'remaining_seconds': remaining,
        'expired': remaining <= 0
    })


def check_test_status(request, test_id):
    """Debug view to check test access status"""
    try:
        group = TestGroup.objects.get(test_id=test_id)
    except TestGroup.DoesNotExist:
        return HttpResponse("<h1>❌ Test topilmadi</h1><p>Bu test ID mavjud emas</p>")
    
    current_time = timezone.now()
    
    status_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Status</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 50px auto;
                padding: 20px;
                background: #f5f5f5;
            }}
            .card {{
                background: white;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 20px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .status {{
                font-size: 24px;
                font-weight: bold;
                margin: 10px 0;
            }}
            .success {{ color: #10b981; }}
            .error {{ color: #ef4444; }}
            .warning {{ color: #f59e0b; }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            td {{
                padding: 8px;
                border-bottom: 1px solid #eee;
            }}
            td:first-child {{
                font-weight: bold;
                width: 150px;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🔍 Test Status Checker</h1>
            <div class="status {'success' if group.time_toogle else 'error'}">
                {'✅ Test OCHIQ' if group.time_toogle else '❌ Test YOPIQ'}
            </div>
        </div>
        
        <div class="card">
            <h2>Test Ma'lumotlari</h2>
            <table>
                <tr>
                    <td>Test nomi:</td>
                    <td>{group.name}</td>
                </tr>
                <tr>
                    <td>Test ID:</td>
                    <td>{group.test_id}</td>
                </tr>
                <tr>
                    <td>Time Toggle:</td>
                    <td class="{'success' if group.time_toogle else 'error'}">
                        {group.time_toogle} {'(Yoqilgan ✅)' if group.time_toogle else '(O\'chirilgan ❌)'}
                    </td>
                </tr>
                <tr>
                    <td>Davomiyligi:</td>
                    <td>{group.time} daqiqa</td>
                </tr>
                <tr>
                    <td>Savollar soni:</td>
                    <td>{group.max_questions} ta</td>
                </tr>
            </table>
        </div>
        
        <div class="card">
            <h2>Vaqt Ma'lumotlari</h2>
            <table>
                <tr>
                    <td>Hozirgi vaqt:</td>
                    <td>{current_time.strftime('%H:%M:%S, %d-%m-%Y')}</td>
                </tr>
                <tr>
                    <td>Boshlanish vaqti:</td>
                    <td>{group.test_start_time.strftime('%H:%M:%S, %d-%m-%Y') if group.test_start_time else '⚠️ Belgilanmagan'}</td>
                </tr>
                <tr>
                    <td>Tugash vaqti:</td>
                    <td>{group.test_end_time.strftime('%H:%M:%S, %d-%m-%Y') if group.test_end_time else '⚠️ Belgilanmagan'}</td>
                </tr>
            </table>
        </div>
        
        <div class="card">
            <h2>Kirish Holati</h2>
            <div style="padding: 15px; background: #f9fafb; border-radius: 8px;">
    """
    
    # Check access conditions
    if not group.time_toogle:
        status_html += """
                <p class="error">❌ <strong>Kirish mumkin emas:</strong> Time toggle o'chirilgan</p>
                <p>👨‍🏫 O'qituvchi testni yoqishi kerak (toggle ON)</p>
        """
    elif not group.test_start_time or not group.test_end_time:
        status_html += """
                <p class="warning">⚠️ <strong>Kirish mumkin emas:</strong> Vaqt belgilanmagan</p>
                <p>👨‍🏫 O'qituvchi test vaqtini belgilashi kerak</p>
        """
    elif current_time < group.test_start_time:
        diff = (group.test_start_time - current_time).total_seconds() / 60
        status_html += f"""
                <p class="warning">⏰ <strong>Test hali boshlanmagan</strong></p>
                <p>Test {group.test_start_time.strftime('%H:%M, %d-%m-%Y')} da boshlanadi</p>
                <p>Qolgan vaqt: {int(diff)} daqiqa</p>
        """
    elif current_time > group.test_end_time:
        status_html += """
                <p class="error">❌ <strong>Test vaqti tugagan</strong></p>
                <p>Bu testga kirish uchun vaqt o'tib ketgan</p>
        """
    else:
        status_html += f"""
                <p class="success">✅ <strong>Testga kirish mumkin!</strong></p>
                <p>📝 <a href="/student/{group.test_id}/" style="color: #10b981; font-weight: bold;">Testni boshlash</a></p>
        """
    
    status_html += """
            </div>
        </div>
    </body>
    </html>
    """
    
    return HttpResponse(status_html)


def student_result(request):
    """Legacy result view - redirects to proper result page"""
    if request.method == "POST":
        group_id = request.POST.get("group_id")
        
        if not group_id:
            return HttpResponse("Group ID topilmadi")
        
        try:
            group = TestGroup.objects.get(id=group_id)
            tests = Test.objects.filter(group=group).order_by('number_of_test')
        except TestGroup.DoesNotExist:
            return HttpResponse("Test guruhi topilmadi")

        total_questions = tests.count()
        correct_count = 0
        results = []

        for t in tests:
            field_name = f"q{t.id}"
            user_answer = request.POST.get(field_name, "").strip()

            if not t.open_option:
                # Yopiq savol
                correct_answer = t.answer.strip() if t.answer else ""
                is_correct = (user_answer == correct_answer)
            else:
                # Ochiq savol
                correct_answer = t.true_open_answer.strip().lower() if t.true_open_answer else ""
                is_correct = (user_answer.lower() == correct_answer)

            if is_correct:
                correct_count += 1

            results.append({
                "number": t.number_of_test,
                "user_answer": user_answer if user_answer else "Bo'sh",
                "correct_answer": correct_answer if correct_answer else "-",
                "is_correct": is_correct
            })

        score = round((correct_count / total_questions) * 100) if total_questions > 0 else 0

        # Grade class
        if score >= 90:
            grade_class = "a-plus"
        elif score >= 70:
            grade_class = "a"
        elif score >= 60:
            grade_class = "b-plus"
        elif score >= 50:
            grade_class = "b"
        elif score >= 40:
            grade_class = "c-plus"
        else:
            grade_class = "c"

        return render(request, "student/result.html", {
            "group": group,
            "results": results,
            "correct_count": correct_count,
            "total_questions": total_questions,
            "score": score,
            "grade_class": grade_class,
        })
    else:
        return redirect('student-home')


from django.views.decorators.csrf import csrf_exempt
import hashlib
import hmac

@csrf_exempt
def telegram_auth(request):
    """
    Authenticate student via Telegram bot
    
    Call this from your Telegram bot when user starts a test:
    POST /student/auth/
    {
        "telegram_id": 123456789,
        "first_name": "John",
        "last_name": "Doe",
        "username": "johndoe"
    }
    
    Returns a session token that can be used to access tests
    """
    if request.method == 'POST':
        import json
        try:
            data = json.loads(request.body)
        except:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        telegram_id = data.get('telegram_id')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        username = data.get('username', '')
        
        if not telegram_id:
            return JsonResponse({'error': 'telegram_id required'}, status=400)
        
        # Create full name
        full_name = f"{first_name} {last_name}".strip()
        if not full_name:
            full_name = username or f"User_{telegram_id}"
        
        # Store in session
        request.session['student_id'] = str(telegram_id)
        request.session['student_name'] = full_name
        request.session['telegram_username'] = username
        
        # Generate session key
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        return JsonResponse({
            'success': True,
            'session_key': session_key,
            'student_name': full_name,
            'message': 'Authentication successful'
        })
    
    return JsonResponse({'error': 'Only POST allowed'}, status=405)


def set_session_from_bot(request, session_key, test_id):
    """
    URL for Telegram bot to redirect users with authentication
    
    Example: /student/start/SESSION_KEY/123456/
    
    This sets the session and redirects to the test
    """
    from django.contrib.sessions.models import Session
    from django.utils import timezone
    
    try:
        # Get session data
        session = Session.objects.get(session_key=session_key)
        if session.expire_date < timezone.now():
            return HttpResponse("Sessiya muddati tugagan. Botda qayta /start buyrug'ini yuboring.")
        
        # Set session for current request
        session_data = session.get_decoded()
        for key, value in session_data.items():
            request.session[key] = value
        
        # Redirect to test
        return redirect('student_test', test_id=test_id)
        
    except Session.DoesNotExist:
        return HttpResponse("Noto'g'ri sessiya. Telegram botda qayta /start buyrug'ini yuboring.")

