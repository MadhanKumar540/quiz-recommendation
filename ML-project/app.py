from flask import Flask, render_template, request
import pandas as pd
import joblib
import random
import time

app = Flask(__name__)

# -----------------------------
# Load trained model and encoder
# -----------------------------
model = joblib.load("quiz_recommendation_model.pkl")
le = joblib.load("course_label_encoder.pkl")

# -----------------------------
# Quiz Questions
# -----------------------------
questions = [
    # Mathematics (7)
    {"q":"If x² + y² = 25 and x+y=7, find xy.", "options":["12","6","8","10"], "answer":1},
    {"q":"Which sequence is neither arithmetic nor geometric?", "options":["2,4,6,8","3,6,12,24","1,2,4,8,16","2,3,5,8,12"], "answer":3},
    {"q":"Clock strikes in 6 hours?", "options":["21","18","27","15"], "answer":2},
    {"q":"Next number in series 2,6,12,20,30,?", "options":["42","40","36","38"], "answer":1},
    {"q":"If log2(x) + log2(x-2) =3, x=?", "options":["2","4","6","8"], "answer":1},
    {"q":"Two balls drawn from 4 red,5 green,6 blue. Probability same color?", "options":["1/3","1/5","7/38","2/9"], "answer":2},
    {"q":"Sum of first n odd numbers = 121. Find n.", "options":["10","11","12","9"], "answer":1},

    # Physics (7)
    {"q":"Block slides down frictionless plane. True statement?", "options":["Acceleration depends on mass","Acceleration depends on angle of incline","Acceleration is zero","Acceleration is always 9.8 m/s²"], "answer":1},
    {"q":"Two resistors 6Ω and 3Ω in parallel. Equivalent resistance?", "options":["2 Ω","3 Ω","9 Ω","1.5 Ω"], "answer":0},
    {"q":"Body of mass m hits wall elastically. Impulse?", "options":["0","2mv","mv","mv²"], "answer":1},
    {"q":"Light from air to glass 30°, n=1.5. Angle of refraction?", "options":["19.5°","20°","30°","45°"], "answer":0},
    {"q":"Particle SHM amplitude A. Max speed?", "options":["A√g","ωA","g/A","A/g"], "answer":1},
    {"q":"Metal rod heated. New resistance?", "options":["R","R(1+αΔL/L)","R(1+ΔL/L)","R(1-αΔL/L)"], "answer":1},
    {"q":"Which is NOT vector quantity?", "options":["Velocity","Acceleration","Work","Force"], "answer":2},

    # C Programming (6)
    {"q":"Output of int x=5; printf('%d', x++ + ++x);?", "options":["11","12","12","13"], "answer":2},
    {"q":"Correctly declare pointer to int?", "options":["int p;","int p;","int &p;","int p;"], "answer":1},
    {"q":"Program: if(a=10,b=20; if(a>b) print A else B). Output?", "options":["A","B","10","20"], "answer":1},
    {"q":"Operator with highest precedence in C?", "options":["+","*","==","&&"], "answer":1},
    {"q":"How many times 'Hello' printed? for(i<5){for(j<i)print}", "options":["5","10","15","20"], "answer":1},
    {"q":"True about arrays in C?", "options":["Array size can be changed dynamically","Array indices start from 1","Array elements different types","Arrays cannot be passed to functions"], "answer":0}
]

skill_map = {
    'Logic': list(range(0,7)),
    'Analytical': list(range(7,14)),
    'Programming': list(range(14,20))
}

correct_answers = [q['answer'] for q in questions]

resources = {
    'Logic': [
        {'title':'Khan Academy – Linear Algebra','url':'https://www.khanacademy.org/math/linear-algebra'},
        {'title':'MIT OpenCourseWare – Linear Algebra','url':'https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/'},
        {'title':'BetterExplained – Linear Algebra Guide','url':'https://betterexplained.com/articles/linear-algebra-guide/'}
    ],
    'Analytical': [
        {'title':'The Physics Classroom','url':'https://www.physicsclassroom.com/'},
        {'title':'HyperPhysics','url':'http://hyperphysics.phy-astr.gsu.edu/hbase/hframe.html'},
        {'title':'MIT OpenCourseWare – Physics I','url':'https://ocw.mit.edu/courses/physics/8-01-physics-i-classical-mechanics-fall-1999/'}
    ],
    'Programming': [
        {'title':'Learn-C.org','url':'https://www.learn-c.org/'},
        {'title':'GeeksforGeeks – C Programming','url':'https://www.geeksforgeeks.org/c-programming-language/'},
        {'title':'Udemy – C Programming For Beginners','url':'https://www.udemy.com/course/c-programming-for-beginners/'}
    ]
}

# -----------------------------
# Helper Functions
# -----------------------------
def compute_user_scores(user_answers):
    total_correct = sum([user_answers[i]==correct_answers[i] for i in range(20)])
    avg_score = round(total_correct/20*100,2)
    
    logic_score = sum([user_answers[i]==correct_answers[i] for i in skill_map['Logic']])
    analytical_score = sum([user_answers[i]==correct_answers[i] for i in skill_map['Analytical']])
    programming_score = sum([user_answers[i]==correct_answers[i] for i in skill_map['Programming']])
    
    creativity_score = round((logic_score+analytical_score)/2,2)
    
    return {
        'logic_score': logic_score,
        'analytical_score': analytical_score,
        'programming_knowledge': programming_score,
        'creativity_score': creativity_score,
        'avg_score': avg_score
    }

def recommend_course_resources(user_scores, avg_quiz_time):
    feature_keys = ['logic_score','creativity_score','analytical_score','programming_knowledge','avg_quiz_time']
    user_df = pd.DataFrame([{k:user_scores[k] for k in feature_keys[:-1]} | {'avg_quiz_time':avg_quiz_time}])
    
    pred_idx = model.predict(user_df)[0]
    pred_course = le.inverse_transform([pred_idx])[0]
    
    skill_scores = {
        'Logic': user_scores['logic_score'],
        'Analytical': user_scores['analytical_score'],
        'Programming': user_scores['programming_knowledge']
    }
    weakest_skill = min(skill_scores, key=skill_scores.get)
    recommended_resources = random.sample(resources[weakest_skill], 2)
    
    return pred_course, weakest_skill, recommended_resources

# -----------------------------
# Routes
# -----------------------------
@app.route("/", methods=["GET","POST"])
def quiz():
    if request.method=="POST":
        user_answers = []
        for i in range(20):
            user_answers.append(int(request.form.get(f"q{i}")))
        start_time = float(request.form.get("start_time"))
        avg_quiz_time = round(time.time() - start_time,2)
        
        scores = compute_user_scores(user_answers)
        recommended_course, weakest_skill, recommended_resources = recommend_course_resources(scores, avg_quiz_time)
        
        return render_template("result.html",
                               recommended_course=recommended_course,
                               weakest_skill=weakest_skill,
                               resources=recommended_resources)
    else:
        start_time = time.time()
        return render_template("quiz.html", questions=questions, start_time=start_time)

if __name__=="__main__":
    app.run(debug=True)