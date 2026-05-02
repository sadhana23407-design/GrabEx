from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'foodlink-dev-key'

# ── In-memory storage (resets on server restart — fine for prototype)
food_listings = []
users = []

# ────────────────────────────
# LANDING & AUTH
# ────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        user = {
            'name':     request.form['name'],
            'email':    request.form['email'],
            'phone':    request.form.get('phone', ''),
            'org_name': request.form.get('org_name', ''),
            'area':     request.form.get('area', ''),
            'role':     request.form['role'],  # donor / recipient / partner
        }
        users.append(user)
        session['user'] = user
        session['credits'] = 0
        return redirect(url_for(f"{user['role']}_dashboard"))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        user = next((u for u in users if u['email'] == email), None)
        if user:
            session['user'] = user
            return redirect(url_for(f"{user['role']}_dashboard"))
        # If user not found, go back to login with error
        return render_template('login.html', error='Email not found. Please sign up first.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ────────────────────────────
# DONOR
# ────────────────────────────

@app.route('/donor')
def donor_dashboard():
    if not session.get('user'):
        return redirect(url_for('login'))
    # Show only this donor's listings
    my_listings = [l for l in food_listings if l['donor'] == session['user']['name']]
    return render_template('donor.html', listings=my_listings)

@app.route('/donor/add', methods=['POST'])
def add_listing():
    if not session.get('user'):
        return redirect(url_for('login'))
    
    prep_hours = int(request.form['prep_hours'])

    # Auto freshness logic
    if prep_hours <= 3:
        freshness = 'green'
    elif prep_hours <= 6:
        freshness = 'yellow'
    else:
        freshness = 'red'

    listing = {
        'id':        len(food_listings) + 1,
        'name':      request.form['food_name'],
        'quantity':  request.form['quantity'],
        'donor':     session['user']['name'],
        'prep_hours': prep_hours,
        'freshness': freshness,
        'pickup_by': request.form['pickup_by'],
        'status':    'available',
        'timestamp': datetime.now().strftime('%I:%M %p'),
    }
    food_listings.append(listing)
    return redirect(url_for('donor_dashboard'))

# ────────────────────────────
# RECIPIENT
# ────────────────────────────

@app.route('/recipient')
def recipient_dashboard():
    if not session.get('user'):
        return redirect(url_for('login'))
    # Show all available listings
    available = [l for l in food_listings if l['status'] == 'available']
    return render_template('recipient.html', listings=available)

@app.route('/recipient/request/<int:listing_id>')
def request_listing(listing_id):
    if not session.get('user'):
        return redirect(url_for('login'))
    listing = next((l for l in food_listings if l['id'] == listing_id), None)
    if listing and listing['status'] == 'available':
        listing['status'] = 'requested'
        listing['requested_by'] = session['user']['name']
    return redirect(url_for('recipient_dashboard'))

# ────────────────────────────
# DELIVERY PARTNER
# ────────────────────────────

@app.route('/partner')
def partner_dashboard():
    if not session.get('user'):
        return redirect(url_for('login'))
    # Show requested + accepted pickups
    pending = [l for l in food_listings if l['status'] in ('requested', 'accepted')]
    delivered = request.args.get('delivered', 0)
    return render_template('partner.html', listings=pending, delivered=delivered)

@app.route('/partner/accept/<int:listing_id>')
def accept_delivery(listing_id):
    if not session.get('user'):
        return redirect(url_for('login'))
    listing = next((l for l in food_listings if l['id'] == listing_id), None)
    if listing and listing['status'] == 'requested':
        listing['status'] = 'accepted'
        listing['partner'] = session['user']['name']
    return redirect(url_for('partner_dashboard'))

@app.route('/partner/deliver/<int:listing_id>')
def complete_delivery(listing_id):
    if not session.get('user'):
        return redirect(url_for('login'))
    listing = next((l for l in food_listings if l['id'] == listing_id), None)
    if listing and listing['status'] == 'accepted':
        listing['status'] = 'delivered'
        session['credits'] = session.get('credits', 0) + 25
        # Flask sessions need this to detect dict changes
        session.modified = True
    return redirect(url_for('partner_dashboard', delivered=1))

# ────────────────────────────
# RUN
# ────────────────────────────

if __name__ == '__main__':
    app.run(debug=True)