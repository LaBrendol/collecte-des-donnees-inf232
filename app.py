from flask import Flask, render_template, request, redirect, url_for, make_response
import psycopg2
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
import os
import io

load_dotenv()

app = Flask(__name__)


def get_db():
    conn = psycopg2.connect(os.getenv("DATABASE_URL"))
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reponses (
            id SERIAL PRIMARY KEY,
            age INTEGER,
            sexe VARCHAR(10),
            lieu_residence VARCHAR(100),
            filiere VARCHAR(50),
            operateur VARCHAR(50),
            internet_aide VARCHAR(5),
            depense INTEGER,
            volume_go FLOAT,
            temps_ligne FLOAT,
            activite VARCHAR(50),
            performance VARCHAR(20),
            date_soumission TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/formulaire')
def formulaire():
    return render_template('formulaire.html')

@app.route('/soumettre', methods=['POST'])
def soumettre():
    try:
        age = request.form['age']
        sexe = request.form['sexe']
        lieu_residence = request.form['lieu_residence']
        filiere = request.form['filiere']
        operateur = request.form['operateur']
        internet_aide = request.form['internet_aide']
        depense = request.form['depense']
        volume = request.form['volume_go']
        temps_ligne = request.form['temps_ligne']
        activite = request.form['activite']
        performance = request.form['performance']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reponses
            (age, sexe, lieu_residence, filiere, operateur,
            internet_aide, depense, volume_go,
            temps_ligne, activite, performance)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (age, sexe, lieu_residence, filiere, operateur,
              internet_aide, depense, volume,
              temps_ligne, activite, performance))
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('merci'))
    except Exception as e:
        return f"Erreur: {str(e)}", 500

@app.route('/merci')
def merci():
    return render_template('merci.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db()
    df = pd.read_sql("SELECT * FROM reponses", conn)
    conn.close()

    if df.empty:
        return render_template('dashboard.html',
            stats=None,
            message="Aucune donnée disponible")

    total = len(df)
    moyenne_temps = round(df['temps_ligne'].mean(), 2)
    moyenne_depense = round(df['depense'].mean(), 2)

    fig_sexe = px.pie(df, names='sexe',
        title='Répartition par Sexe')
    graph_sexe = fig_sexe.to_html(full_html=False)

    fig_filiere = px.pie(df, names='filiere',
        title='Répartition par Filière')
    graph_filiere = fig_filiere.to_html(full_html=False)

    fig_perf = px.histogram(df, x='performance',
        title='Distribution des Performances',
        color='performance')
    graph_perf = fig_perf.to_html(full_html=False)

    fig_temps = px.histogram(df, x='temps_ligne',
        title="Temps en ligne par étudiant (h/jour)")
    graph_temps = fig_temps.to_html(full_html=False)

    fig_scatter = px.scatter(df,
        x='temps_ligne', y='performance',
        color='filiere',
        title='Temps Internet vs Performance',
        labels={
            'temps_ligne': 'Temps en ligne (h/jour)',
            'performance': 'Performance académique'
        })
    graph_scatter = fig_scatter.to_html(full_html=False)

    stats = {
        'total': total,
        'moyenne_temps': moyenne_temps,
        'moyenne_depense': moyenne_depense,
        'max_temps': df['temps_ligne'].max(),
        'min_temps': df['temps_ligne'].min(),
        'mode_performance': df['performance'].mode()[0],
        'mode_filiere': df['filiere'].mode()[0],
    }

    return render_template('dashboard.html',
        stats=stats,
        graph_sexe=graph_sexe,
        graph_filiere=graph_filiere,
        graph_perf=graph_perf,
        graph_temps=graph_temps,
        graph_scatter=graph_scatter,
        tables=df.to_html(classes='table', index=False))

@app.route('/export')
def export():
    conn = get_db()
    df = pd.read_sql("SELECT * FROM reponses", conn)
    conn.close()
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = \
        "attachment; filename=donnees.csv"
    response.headers["Content-type"] = "text/csv"
    return response

@app.route('/ping')
def ping():
    return "OK", 200

if __name__ == '__main__':
    app.run(debug=True)