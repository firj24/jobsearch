from flask import Flask, render_template, request, jsonify
from symspellpy.symspellpy import SymSpell, Verbosity
from sklearn.svm import SVC
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pandas as pd

app = Flask(__name__)

# Load data
data = pd.read_csv('DataSTK.csv', encoding='ISO-8859-1')

# Preprocessing data
data['descriptions'] = data['descriptions']
data['job_title'] = data['job_title'].str.lower()
data['combined'] = data['job_title'] + " " + data['descriptions']

# TF-IDF for combined column
vectorizer = TfidfVectorizer()
X_tfidf = vectorizer.fit_transform(data['combined'])

# SVM Model for category classification
svm_model = SVC(kernel='linear', probability=True)
svm_model.fit(X_tfidf, data['category'])

# TF-IDF for job titles
title_vectorizer = TfidfVectorizer()
title_matrix = title_vectorizer.fit_transform(data['job_title'])

# Initialize SymSpell
sym_spell = SymSpell(max_dictionary_edit_distance=2, prefix_length=7)

# Add unique words to SymSpell dictionary
unique_words = set()
for title in data['job_title']:
    words = title.split()
    unique_words.update(words)

for word in unique_words:
    sym_spell.create_dictionary_entry(word, 1)

# Function to correct spelling
def correct_spelling_symspell(query):
    corrected_query = []
    for word in query.split():
        suggestions = sym_spell.lookup(word, Verbosity.CLOSEST, max_edit_distance=2)
        if suggestions:
            corrected_query.append(suggestions[0].term)
        else:
            corrected_query.append(word)
    return ' '.join(corrected_query)

# Function to predict category
def predict_category(user_query):
    user_query = user_query.lower()
    combined_query = user_query
    query_tfidf = vectorizer.transform([combined_query])
    predicted_category = svm_model.predict(query_tfidf)[0]
    return predicted_category

# Function to recommend jobs
def recommend_with_svm_and_cosine(user_query, filtered_data=None, k=5):
    user_query = correct_spelling_symspell(user_query.lower())
    if filtered_data is None:
        filtered_data = data

    query_tfidf = title_vectorizer.transform([user_query])
    filtered_matrix = title_vectorizer.transform(filtered_data['job_title'])
    similarity_scores = cosine_similarity(query_tfidf, filtered_matrix)
    ranked_indices = similarity_scores.argsort()[0][::-1][:k]

    recommendations = []
    for i, index in enumerate(ranked_indices):
        job = filtered_data.iloc[index]  # Ambil baris pekerjaan berdasarkan indeks
        recommendations.append((
            index,  # job_id
            job['job_title'].title(),  # job_title
            job['company'],  # company
            job['category'],  # category
            similarity_scores[0][index]  # similarity_score
        ))

    return recommendations

# Main route for search page
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        user_query = request.form['user_query'].strip()
        selected_category = request.form['category'].strip()  # Ambil kategori dari form

        # Validasi input
        if not user_query and not selected_category:
            return render_template("index.html", recommendations=[], query="Invalid input!", selected_category='', random_jobs=None)

        # Filter berdasarkan kategori jika kategori dipilih
        if selected_category:
            filtered_data = data[data['category'].str.lower() == selected_category.lower()]
        else:
            filtered_data = data

        # Lakukan pencarian hanya pada data yang telah difilter
        recommendations = recommend_with_svm_and_cosine(user_query, filtered_data)

        return render_template("index.html", recommendations=recommendations, query=user_query, selected_category=selected_category, random_jobs=None)
    else:
        # Initial load does not need random_jobs since pagination will handle it via AJAX
        return render_template("index.html", recommendations=None, query='', selected_category='', random_jobs=None)

# Route for jobs by category
@app.route("/category/<category_name>")
def category_jobs(category_name):
    page = request.args.get('page', 1, type=int)
    jobs_per_page = 15

    # Filter pekerjaan berdasarkan kategori
    filtered_data = data[data['category'].str.lower() == category_name.lower()]

    total_jobs = len(filtered_data)
    total_pages = (total_jobs + jobs_per_page - 1) // jobs_per_page

    # Ambil data untuk halaman saat ini
    start_idx = (page - 1) * jobs_per_page
    end_idx = start_idx + jobs_per_page
    jobs = filtered_data.iloc[start_idx:end_idx].reset_index()

    # Ubah job_title menjadi title case
    jobs['job_title'] = jobs['job_title'].apply(lambda x: x.title())

    return render_template(
        "category.html",
        jobs=jobs.to_dict(orient='records'),
        category=category_name,
        current_page=page,
        total_pages=total_pages
    )

# Endpoint for autocomplete
@app.route("/autocomplete", methods=["GET"])
def autocomplete():
    query = request.args.get('q', '').lower()
    suggestions = []
    if query:
        # Cari job titles yang mengandung query
        matches = data[data['job_title'].str.contains(query, case=False, na=False)]
        suggestions = matches['job_title'].drop_duplicates().tolist()[:5]  # Ambil 5 saran teratas
    return jsonify(suggestions)

# Endpoint for loading jobs via AJAX
@app.route("/load_jobs", methods=["GET"])
def load_jobs():
    page = request.args.get('page', 1, type=int)
    jobs_per_page = 50  # Sesuaikan dengan kebutuhan

    # Jika ada filter kategori
    category = request.args.get('category', '').lower()
    if category:
        filtered_data = data[data['category'].str.lower() == category]
    else:
        # Jika tidak ada kategori, acak data
        filtered_data = data.sample(frac=1).reset_index(drop=True)

    total_jobs = len(filtered_data)
    total_pages = (total_jobs + jobs_per_page - 1) // jobs_per_page

    # Ambil data untuk halaman saat ini
    start_idx = (page - 1) * jobs_per_page
    end_idx = start_idx + jobs_per_page
    jobs = filtered_data.iloc[start_idx:end_idx].reset_index()
    jobs['job_title'] = jobs['job_title'].str.title()

    jobs_list = jobs.to_dict(orient='records')

    return jsonify({
        'jobs': jobs_list,
        'total_pages': total_pages,
        'current_page': page
    })

# Endpoint for job detail via AJAX
@app.route("/job_detail/<int:job_id>", methods=["GET"])
def job_detail_ajax(job_id):
    if job_id < 0 or job_id >= len(data):
        return jsonify({'error': 'Job not found'}), 404

    job = data.iloc[job_id]
    job_details = {
        "job_title": job['job_title'].title(),
        "company": job['company'],
        "descriptions": job['descriptions'],
        "location": job.get('location', 'N/A'),
        "category": job['category'],
        "subcategory": job.get('subcategory', 'N/A'),
        "type": job.get('type', 'N/A')
    }
    return jsonify(job_details)

# Route untuk halaman detail pekerjaan
@app.route("/job/<int:job_id>")
def job_detail(job_id):
    if job_id < 0 or job_id >= len(data):
        return render_template("404.html"), 404

    job = data.iloc[job_id]
    job_details = {
        "job_title": job['job_title'].title(),
        "company": job['company'],
        "descriptions": job['descriptions'],
        "location": job.get('location', 'N/A'),
        "category": job['category'],
        "subcategory": job.get('subcategory', 'N/A'),
        "type": job.get('type', 'N/A')
    }
    return render_template("job_detail.html", job=job_details)

# Custom 404 error handler
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(debug=True)
