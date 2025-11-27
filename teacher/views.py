# teacher/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta
from teacher.models import *
from django.http import HttpResponse
from django.db.models import Q, Count, Avg, Max, Min
import math
import json

# teacher/views.py - Add these imports at the top
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta
from teacher.models import *
from django.http import HttpResponse
from django.db.models import Q, Count, Avg, Max, Min
import math
import json


def teacher_home(request):
    """Teacher home page"""
    return render(request, 'teacher/home.html')


# ✅ Add this debug view - VERY USEFUL for troubleshooting
def list_all_tests(request):
    """Debug view to list all tests in database"""
    tests = TestGroup.objects.all().order_by('id')
    
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>All Tests - Debug</title>
        <style>
            body { 
                font-family: Arial; 
                max-width: 1200px; 
                margin: 50px auto; 
                padding: 20px;
                background: #f5f5f5;
            }
            h1 { color: #333; }
            table { 
                width: 100%; 
                border-collapse: collapse;
                background: white;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            th, td { 
                padding: 12px; 
                border: 1px solid #ddd; 
                text-align: left; 
            }
            th { 
                background: #333; 
                color: white;
                font-weight: 600;
            }
            tr:hover { background: #f9fafb; }
            .copy-btn { 
                background: #10b981; 
                color: white; 
                padding: 6px 12px; 
                border: none; 
                border-radius: 4px; 
                cursor: pointer; 
                font-weight: 600;
            }
            .copy-btn:hover { background: #059669; }
            .test-link { 
                color: #3b82f6; 
                font-weight: bold;
                text-decoration: none;
            }
            .test-link:hover { color: #2563eb; }
            .status-on { color: #10b981; font-weight: bold; }
            .status-off { color: #ef4444; font-weight: bold; }
            .info-box {
                background: white;
                padding: 20px;
                margin: 20px 0;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            code {
                background: #f3f4f6;
                padding: 4px 8px;
                border-radius: 4px;
                font-family: monospace;
            }
            .back-btn {
                display: inline-block;
                padding: 10px 20px;
                background: #6366f1;
                color: white;
                text-decoration: none;
                border-radius: 6px;
                margin-bottom: 20px;
            }
        </style>
    </head>
    <body>
        <a href="/teacher/" class="back-btn">← Back to Teacher Home</a>
        <h1>🔍 All Tests in Database</h1>
        <p style="color: #666; margin-bottom: 20px;">Total: <strong>""" + str(tests.count()) + """</strong> tests</p>
        
        <table>
            <thead>
                <tr>
                    <th>DB ID</th>
                    <th>Test Name</th>
                    <th>Test ID (6 digits)</th>
                    <th>Questions</th>
                    <th>Time Toggle</th>
                    <th>Student Access Link</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
    """
    
    if tests.count() == 0:
        html += """
                <tr>
                    <td colspan="7" style="text-align: center; padding: 40px; color: #999;">
                        <h2 style="color: #ef4444;">⚠️ No tests found!</h2>
                        <p>You need to create a test first.</p>
                        <a href="/teacher/add_test_group/" style="color: #3b82f6; font-weight: bold;">+ Create New Test</a>
                    </td>
                </tr>
        """
    else:
        for test in tests:
            toggle_status = "✅ ON" if test.time_toogle else "❌ OFF"
            status_class = "status-on" if test.time_toogle else "status-off"
            
            html += f"""
                <tr>
                    <td><strong>#{test.id}</strong></td>
                    <td>{test.name}</td>
                    <td><code>{test.test_id}</code></td>
                    <td>{test.max_questions} ta</td>
                    <td class="{status_class}">{toggle_status}</td>
                    <td>
                        <a href="/student/{test.test_id}/" class="test-link" target="_blank">
                            /student/{test.test_id}/
                        </a>
                    </td>
                    <td>
                        <button class="copy-btn" onclick="copyToClipboard('{test.test_id}')">
                            Copy ID
                        </button>
                    </td>
                </tr>
            """
    
    html += """
            </tbody>
        </table>
        
        <div class="info-box">
            <h3>📝 How to Access Tests:</h3>
            <ol>
                <li><strong>For Students:</strong>
                    <ul>
                        <li>Go to: <code>http://127.0.0.1:8000/student/</code></li>
                        <li>Enter the 6-digit Test ID from table above</li>
                        <li>Make sure Time Toggle is <span class="status-on">✅ ON</span></li>
                    </ul>
                </li>
                <li><strong>Direct Link:</strong> Click the blue link in "Student Access Link" column</li>
                <li><strong>Check Status:</strong> <code>/student/status/TEST_ID/</code> to debug access issues</li>
            </ol>
        </div>
        
        <div class="info-box">
            <h3>🔧 Quick Links:</h3>
            <p>
                <a href="/teacher/test_db/" style="color: #3b82f6; margin-right: 15px;">📊 Test Database</a>
                <a href="/teacher/add_test_group/" style="color: #10b981; margin-right: 15px;">➕ Create New Test</a>
                <a href="/admin/" style="color: #6366f1;">⚙️ Admin Panel</a>
            </p>
        </div>
        
        <script>
            function copyToClipboard(text) {
                navigator.clipboard.writeText(text).then(() => {
                    alert('✅ Test ID copied: ' + text + '\\n\\nShare this with students!');
                }).catch(err => {
                    alert('Failed to copy: ' + err);
                });
            }
        </script>
    </body>
    </html>
    """
    
    return HttpResponse(html)

    
def test_db(request):
    test_groups = TestGroup.objects.all().order_by('id')
    
    # ✅ Auto-disable time_toggle for expired tests
    current_time = timezone.now()
    
    for group in test_groups:
        # Check if test has ended
        if group.time_toogle and group.test_end_time:
            if current_time > group.test_end_time:
                # Automatically turn off time_toggle
                group.time_toogle = False
                group.save()
    
    # Refresh queryset to reflect changes
    test_groups = TestGroup.objects.all().order_by('id')
    
    return render(request, 'teacher/test_db.html', {'test_groups': test_groups})


def toggle_time(request, id):
    group = get_object_or_404(TestGroup, id=id)

    # Toggle qiymatini teskarisiga o'tkazamiz
    group.time_toogle = not group.time_toogle

    now = timezone.now()

    if group.time_toogle:
        # Yoqilsa → vaqt qo'yiladi
        group.test_start_time = now
        group.test_end_time = now + timedelta(minutes=group.time)
    else:
        # O'chirilsa → tugash vaqtini tozalaymiz
        group.test_start_time = None
        group.test_end_time = None

    group.save()
    return redirect('test_db')


def start_test(request, id):
    # Faqat POST orqali boshlash
    if request.method == 'POST':
        tg = get_object_or_404(TestGroup, id=id)
        # Agar vaqt yoqilgan bo'lsa boshlashga ruxsat beramiz
        if tg.time_toogle:
            now = timezone.now()
            tg.test_start_time = now
            tg.test_end_time = now + timedelta(minutes=tg.time)
            tg.save()
    return redirect('test_db')

def toggle_time(request, id):
    group = get_object_or_404(TestGroup, id=id)

    # Toggle qiymatini teskarisiga o‘tkazamiz
    group.time_toogle = not group.time_toogle

    now = timezone.now()

    if group.time_toogle:
        # Yoqilsa → vaqt qo‘yiladi
        group.test_start_time = now
        group.test_end_time = now + timedelta(minutes=group.time)
    else:
        # O‘chirilsa → tugash vaqtini tozalaymiz
        group.test_start_time = None
        group.test_end_time = None

    group.save()
    return redirect('test_db')



# test guruhini qo'shish


def add_test_group(request):
    if request.method == "POST":
        name = request.POST.get("name")
        max_questions = request.POST.get("max_questions")
        pdf = request.FILES.get("pdf")
        duration = int(request.POST.get("duration") or 30)
        specific_code = request.POST.get("specific_code")

        # Majburiy maydonlar tekshiruvi
        if not max_questions.isdigit():
            return HttpResponse("Savollar soni faqat raqam bo‘lishi kerak!", status=400)

        if pdf is None:
            return HttpResponse("PDF fayl yuklanishi shart!", status=400)

        if not specific_code.isdigit():
            return HttpResponse("Test ID faqat raqam bo‘lishi mumkin!", status=400)

        if len(specific_code) != 6:
            return HttpResponse("Test ID aynan 6 xonali bo‘lishi kerak!", status=400)

        group = TestGroup.objects.create(
            name=name,
            max_questions=int(max_questions),   # ✅ asosiy tuzatish
            pdf=pdf,
            time=int(duration),
            test_id=specific_code
        )

        return redirect("add_tests", group_id=group.id)

    return render(request, "teacher/add_test_group.html")


def add_tests(request, group_id):
    group = get_object_or_404(TestGroup, id=group_id)
    max_q = group.max_questions
    return render(request, "teacher/test_add.html", {
        "max_questions_range": range(1, group.max_questions + 1),
        "max_options": 5,
        "group_id": group_id   
    })





# teacher/views.py - Updated save_tests function

def save_tests(request, group_id):
    group = get_object_or_404(TestGroup, id=group_id)

    if request.method == "POST":
        max_q = group.max_questions

        for i in range(1, max_q + 1):
            open_option = request.POST.get(f"open_option_{i}") == "on"
            open_answer = request.POST.get(f"open_answer_{i}")
            correct = request.POST.get(f"correct_{i}")
            option_count = int(request.POST.get(f"option_count_{i}", 4))

            # ✅ Use update_or_create instead of create
            Test.objects.update_or_create(
                group=group,
                number_of_test=i,
                defaults={
                    'number_of_options': option_count if not open_option else None,
                    'open_option': open_option,
                    'true_open_answer': open_answer if open_option else None,
                    'answer': correct if not open_option else None
                }
            )

    return redirect("test_db")
def test_change(request, group_id):
    group = get_object_or_404(TestGroup, id=group_id)
    tests = Test.objects.filter(group=group).order_by('number_of_test')
    return render(request, "teacher/test_change.html", {
        "group": group,
        "tests": tests
    })



# teacher/views.py - Enhanced Rasch Analysis Views



def test_results_general(request, group_id):
    """Show general test results without Rasch analysis"""
    group = get_object_or_404(TestGroup, id=group_id)
    
    # Get all submitted attempts for this test group
    attempts = StudentTestAttempt.objects.filter(
        group=group,
        submitted=True
    ).order_by('-score')
    
    # Calculate statistics
    total_attempts = attempts.count()
    
    if total_attempts > 0:
        avg_score = attempts.aggregate(Avg('score'))['score__avg']
        max_score = attempts.aggregate(Max('score'))['score__max']
        min_score = attempts.aggregate(Min('score'))['score__min']
        
        # Pass rate (score >= 60)
        passed = attempts.filter(score__gte=60).count()
        pass_rate = (passed / total_attempts * 100) if total_attempts > 0 else 0
    else:
        avg_score = max_score = min_score = pass_rate = 0
    
    # Get detailed results for each student
    results = []
    for attempt in attempts:
        answers = StudentAnswer.objects.filter(attempt=attempt)
        correct_count = answers.filter(is_correct=True).count()
        total_count = answers.count()
        
        results.append({
            'attempt': attempt,
            'correct_count': correct_count,
            'total_count': total_count,
            'wrong_count': total_count - correct_count,
            'duration': (attempt.end_time - attempt.start_time).total_seconds() / 60 if attempt.end_time else None
        })
    
    context = {
        'group': group,
        'results': results,
        'total_attempts': total_attempts,
        'avg_score': round(avg_score, 2) if avg_score else 0,
        'max_score': round(max_score, 2) if max_score else 0,
        'min_score': round(min_score, 2) if min_score else 0,
        'pass_rate': round(pass_rate, 2),
    }
    
    return render(request, 'teacher/test_results_general.html', context)


def test_results_rasch(request, group_id):
    """Show test results with proper Rasch model analysis"""
    group = get_object_or_404(TestGroup, id=group_id)
    
    # Get all submitted attempts
    attempts = StudentTestAttempt.objects.filter(
        group=group,
        submitted=True
    )
    
    if attempts.count() == 0:
        return render(request, 'teacher/test_results_rasch.html', {
            'group': group,
            'error': 'Hali hech kim test topshirmagan'
        })
    
    # Get all tests for this group
    tests = Test.objects.filter(group=group).order_by('number_of_test')
    total_students = attempts.count()
    
    # ========== ITEM DIFFICULTY ANALYSIS (Rasch) ==========
    test_stats = []
    difficulty_chart_data = []
    correct_count_chart_data = []
    
    for test in tests:
        answers = StudentAnswer.objects.filter(test=test, attempt__submitted=True)
        total = answers.count()
        correct = answers.filter(is_correct=True).count()
        
        if total > 0:
            p_value = correct / total
            # Rasch difficulty: log((1-p)/p) - higher means harder
            p_safe = max(0.01, min(0.99, p_value))
            difficulty_logit = math.log((1 - p_safe) / p_safe)
            
            # Categorize difficulty
            if p_value >= 0.85:
                difficulty_label = "Juda oson"
                difficulty_class = "diff-very-easy"
            elif p_value >= 0.70:
                difficulty_label = "Oson"
                difficulty_class = "diff-easy"
            elif p_value >= 0.50:
                difficulty_label = "O'rtacha"
                difficulty_class = "diff-medium"
            elif p_value >= 0.30:
                difficulty_label = "Qiyin"
                difficulty_class = "diff-hard"
            else:
                difficulty_label = "Juda qiyin"
                difficulty_class = "diff-very-hard"
            
            test_stats.append({
                'test': test,
                'correct_count': correct,
                'total_count': total,
                'p_value': round(p_value * 100, 2),
                'difficulty_logit': round(difficulty_logit, 2),
                'difficulty_label': difficulty_label,
                'difficulty_class': difficulty_class
            })
            
            # Data for chart
            difficulty_chart_data.append({
                'question': test.number_of_test,
                'difficulty': round(difficulty_logit, 2)
            })
            
            correct_count_chart_data.append({
                'question': test.number_of_test,
                'correct': correct
            })
    
    # ========== STUDENT ABILITY ANALYSIS (Rasch) ==========
    student_results = []
    
    for attempt in attempts:
        answers = StudentAnswer.objects.filter(attempt=attempt)
        correct_count = answers.filter(is_correct=True).count()
        total_count = answers.count()
        
        if total_count > 0:
            score_proportion = correct_count / total_count
            
            # Rasch ability estimate: log(p/(1-p))
            p_safe = max(0.01, min(0.99, score_proportion))
            ability_logit = math.log(p_safe / (1 - p_safe))
            
            # Simple Rasch score calculation (scaled)
            rasch_score = 50 + (10 * ability_logit)  # Scale to mean=50, sd=10
            
            # Get grade level based on Rasch score
            if rasch_score >= 70:
                level = "A+"
                ability_class = "ability-excellent"
            elif rasch_score >= 64:
                level = "A"
                ability_class = "ability-excellent"
            elif rasch_score >= 60:
                level = "B+"
                ability_class = "ability-good"
            elif rasch_score >= 50:
                level = "B"
                ability_class = "ability-good"
            elif rasch_score >= 42:
                level = "C+"
                ability_class = "ability-average"
            elif rasch_score >= 35:
                level = "C"
                ability_class = "ability-poor"
            else:
                level = "NC"
                ability_class = "ability-weak"
            
            student_results.append({
                'attempt': attempt,
                'correct_count': correct_count,
                'total_count': total_count,
                'score': attempt.score,
                'ability_logit': round(ability_logit, 2),
                'rasch_score': round(rasch_score, 2),
                'level': level,
                'ability_class': ability_class
            })
    
    # Sort by Rasch score
    student_results.sort(key=lambda x: x['rasch_score'], reverse=True)
    
    # Calculate distribution statistics
    grade_distribution = {}
    for result in student_results:
        level = result['level']
        grade_distribution[level] = grade_distribution.get(level, 0) + 1
    
    context = {
        'group': group,
        'test_stats': test_stats,
        'student_results': student_results,
        'total_students': total_students,
        'total_questions': tests.count(),
        'difficulty_chart_data': json.dumps(difficulty_chart_data),
        'correct_count_chart_data': json.dumps(correct_count_chart_data),
        'grade_distribution': grade_distribution,
    }
    
    return render(request, 'teacher/test_results_rasch.html', context)


def get_difficulty_label(difficulty):
    """Convert difficulty value to label"""
    if difficulty < -1.5:
        return "Juda oson"
    elif difficulty < -0.5:
        return "Oson"
    elif difficulty < 0.5:
        return "O'rtacha"
    elif difficulty < 1.5:
        return "Qiyin"
    else:
        return "Juda qiyin"


def get_ability_label(ability):
    """Convert ability value to label"""
    if ability < -1.5:
        return "Zaif"
    elif ability < -0.5:
        return "Qoniqarsiz"
    elif ability < 0.5:
        return "Qoniqarli"
    elif ability < 1.5:
        return "Yaxshi"
    else:
        return "A'lo"