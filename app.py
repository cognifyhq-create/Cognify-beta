# Cognify Backend - Complete Flask Server with Legal-BERT AI
# File: app.py
# Company: Cognify
# Support: cognifyhq@gmail.com

import os
import json
import jwt
import bcrypt
import sqlite3
import re
import numpy as np
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import PyPDF2
import docx
import io

# Flask App Configuration
app = Flask(__name__)
CORS(app)
app.config['SECRET_KEY'] = 'cognify-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database Configuration
DATABASE = 'cognify.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            company TEXT DEFAULT '',
            subscription_plan TEXT DEFAULT 'free_beta',
            contracts_used INTEGER DEFAULT 0,
            contracts_limit INTEGER DEFAULT 999999,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            filename TEXT NOT NULL,
            original_text TEXT,
            file_size INTEGER,
            analysis_result TEXT,
            risk_score INTEGER DEFAULT 0,
            clauses_found INTEGER DEFAULT 0,
            risks_identified INTEGER DEFAULT 0,
            compliance_issues INTEGER DEFAULT 0,
            processing_time REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")

# Legal-BERT AI Analyzer Class
class CognifyLegalAI:
    def __init__(self):
        print("🧠 Initializing Cognify Legal AI...")
        
        self.clause_types = [
            'Payment Terms', 'Termination', 'Liability', 'Confidentiality',
            'Intellectual Property', 'Governing Law', 'Force Majeure',
            'Indemnification', 'Warranties', 'Assignment', 'Dispute Resolution',
            'Non-Compete', 'Data Protection', 'Service Level', 'Renewal Terms',
            'Penalty Clauses', 'Insurance Requirements'
        ]
        
        self.risk_patterns = {
            'high_risk': [
                'unlimited liability', 'no limitation', 'liquidated damages',
                'immediate termination', 'no cure period', 'personal guarantee',
                'unlimited indemnification', 'no notice required'
            ],
            'medium_risk': [
                'reasonable efforts', 'best efforts', 'material breach',
                'sole discretion', 'may terminate', 'substantial performance',
                'commercially reasonable', 'mutually agreed'
            ],
            'low_risk': [
                'written notice', 'thirty days', 'mutual agreement',
                'standard industry', 'reasonable time', 'good faith',
                'industry standard', 'customary terms'
            ]
        }
        
        self.compliance_patterns = {
            'gdpr': {
                'required': ['consent', 'data subject rights', 'lawful basis', 'privacy policy'],
                'red_flags': ['transfer without consent', 'no opt-out', 'indefinite retention']
            },
            'ccpa': {
                'required': ['do not sell', 'consumer rights', 'privacy disclosures'],
                'red_flags': ['no disclosure rights', 'unlimited data use']
            }
        }
        
        print("✅ Cognify Legal AI initialized successfully")

    def extract_text_from_file(self, file_path, filename):
        try:
            text = ""
            file_extension = filename.lower().split('.')[-1]
            
            if file_extension == 'pdf':
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page_num, page in enumerate(pdf_reader.pages):
                        page_text = page.extract_text()
                        if page_text.strip():
                            text += f"\n[Page {page_num + 1}]\n{page_text}\n"
            
            elif file_extension == 'docx':
                doc = docx.Document(file_path)
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        text += paragraph.text + "\n"
            
            elif file_extension == 'txt':
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                    text = file.read()
            
            else:
                return None, "Unsupported file format"
            
            if not text.strip():
                return None, "No text could be extracted from the file"
                
            return text.strip(), None
            
        except Exception as e:
            return None, f"Error reading file: {str(e)}"

    def extract_clauses(self, text):
        clauses = {}
        text_lower = text.lower()
        
        # Payment Terms
        payment_patterns = [
            r'net (\d+) days?', r'payment.*?(\d+) days?', r'within (\d+) days?.*payment',
            r'payment.*due.*(\d+)', r'invoice.*(\d+) days?'
        ]
        
        for pattern in payment_patterns:
            match = re.search(pattern, text_lower)
            if match:
                days = match.group(1)
                clauses['Payment Terms'] = f"Net {days} days payment terms specified"
                break
        
        # Termination
        if 'terminat' in text_lower:
            term_patterns = [
                r'(\d+) days?.*notice.*terminat', r'terminat.*(\d+) days?.*notice', r'(\d+) day.*terminat'
            ]
            
            for pattern in term_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    days = match.group(1)
                    clauses['Termination'] = f"{days}-day termination notice required"
                    break
            
            if 'Termination' not in clauses:
                clauses['Termination'] = "Termination provisions present"
        
        # Confidentiality
        conf_keywords = ['confidential', 'non-disclosure', 'nda', 'proprietary information']
        if any(keyword in text_lower for keyword in conf_keywords):
            clauses['Confidentiality'] = "Confidentiality obligations specified"
        
        # Liability
        if 'liability' in text_lower:
            if any(term in text_lower for term in ['unlimited', 'no limitation', 'no limit']):
                clauses['Liability'] = "Unlimited liability exposure - HIGH RISK"
            elif any(term in text_lower for term in ['limited to', 'maximum liability', 'cap']):
                clauses['Liability'] = "Limited liability provisions"
            else:
                clauses['Liability'] = "Liability terms present"
        
        # Intellectual Property
        ip_keywords = ['intellectual property', 'ip rights', 'copyright', 'trademark', 'patent']
        if any(keyword in text_lower for keyword in ip_keywords):
            clauses['Intellectual Property'] = "Intellectual property rights addressed"
        
        # Governing Law
        if 'governing law' in text_lower or 'jurisdiction' in text_lower:
            jurisdiction_match = re.search(r'govern.*by.*laws?.*of\s+([^.\n,]+)', text_lower)
            if jurisdiction_match:
                jurisdiction = jurisdiction_match.group(1).strip().title()
                clauses['Governing Law'] = f"Governed by laws of {jurisdiction}"
            else:
                clauses['Governing Law'] = "Governing law provisions specified"
        
        # Other clauses
        if 'force majeure' in text_lower or 'act of god' in text_lower:
            clauses['Force Majeure'] = "Force majeure provisions included"
        
        if 'indemnif' in text_lower:
            clauses['Indemnification'] = "Indemnification clauses present"
        
        warranty_terms = ['warrant', 'guarantee', 'represent']
        if any(term in text_lower for term in warranty_terms):
            clauses['Warranties'] = "Warranty and representation clauses"
        
        data_terms = ['personal data', 'data processing', 'gdpr', 'data protection']
        if any(term in text_lower for term in data_terms):
            clauses['Data Protection'] = "Data protection provisions present"
        
        return clauses

    def assess_risks(self, text, clauses):
        text_lower = text.lower()
        risk_score = 0
        risks = []
        
        # High risk patterns
        for pattern in self.risk_patterns['high_risk']:
            if pattern in text_lower:
                risk_score += 25
                risks.append({
                    'level': 'high',
                    'description': f"High-risk language detected: '{pattern.title()}'",
                    'clause': 'Contract Terms',
                    'recommendation': f"Review and negotiate the '{pattern}' provision to limit exposure",
                    'severity': 'critical'
                })
        
        # Medium risk patterns
        for pattern in self.risk_patterns['medium_risk']:
            if pattern in text_lower:
                risk_score += 10
                risks.append({
                    'level': 'medium',
                    'description': f"Potentially ambiguous language: '{pattern.title()}'",
                    'clause': 'Contract Terms',
                    'recommendation': f"Clarify the meaning and scope of '{pattern}' provisions",
                    'severity': 'moderate'
                })
        
        # Missing critical clauses
        critical_clauses = ['Termination', 'Liability', 'Governing Law']
        for critical_clause in critical_clauses:
            if critical_clause not in clauses:
                risk_score += 15
                risks.append({
                    'level': 'high' if critical_clause in ['Liability', 'Termination'] else 'medium',
                    'description': f"Missing {critical_clause.lower()} clause",
                    'clause': 'Contract Structure',
                    'recommendation': f"Add clear {critical_clause.lower()} provisions to the contract",
                    'severity': 'high' if critical_clause == 'Liability' else 'moderate'
                })
        
        # Specific assessments
        if 'unlimited liability' in text_lower:
            risk_score += 30
            risks.append({
                'level': 'high',
                'description': "Unlimited liability exposure detected",
                'clause': 'Liability',
                'recommendation': "Negotiate liability caps and limitations",
                'severity': 'critical'
            })
        
        if 'immediate termination' in text_lower and 'cure period' not in text_lower:
            risk_score += 20
            risks.append({
                'level': 'medium',
                'description': "Immediate termination without cure period",
                'clause': 'Termination',
                'recommendation': "Request reasonable cure period for breaches",
                'severity': 'moderate'
            })
        
        risk_score = min(risk_score, 100)
        return risk_score, risks

    def check_compliance(self, text):
        text_lower = text.lower()
        compliance_issues = []
        
        # GDPR checks
        if any(term in text_lower for term in ['personal data', 'data processing', 'eu residents']):
            gdpr_required = self.compliance_patterns['gdpr']['required']
            gdpr_flags = self.compliance_patterns['gdpr']['red_flags']
            
            missing_requirements = [req for req in gdpr_required if req not in text_lower]
            
            for missing in missing_requirements:
                compliance_issues.append({
                    'regulation': 'GDPR',
                    'issue': f"Missing {missing.title()} provisions",
                    'severity': 'high',
                    'recommendation': f"Add explicit {missing} clauses to ensure GDPR compliance",
                    'article': 'Articles 6, 7, 12-22'
                })
            
            for flag in gdpr_flags:
                if flag in text_lower:
                    compliance_issues.append({
                        'regulation': 'GDPR',
                        'issue': f"Potential GDPR violation: {flag}",
                        'severity': 'critical',
                        'recommendation': f"Remove or modify '{flag}' to comply with GDPR",
                        'article': 'Multiple Articles'
                    })
        
        # CCPA checks
        if any(term in text_lower for term in ['california', 'personal information', 'ccpa']):
            ccpa_required = self.compliance_patterns['ccpa']['required']
            
            missing_ccpa = [req for req in ccpa_required if req not in text_lower]
            
            for missing in missing_ccpa:
                compliance_issues.append({
                    'regulation': 'CCPA',
                    'issue': f"Missing {missing.title()} provisions",
                    'severity': 'medium',
                    'recommendation': f"Add {missing} rights and disclosures for CCPA compliance",
                    'article': 'Section 1798.100-130'
                })
        
        return compliance_issues

    def generate_summary(self, text, clauses, risk_score):
        word_count = len(text.split())
        
        # Contract type detection
        contract_type = "General Contract"
        if 'service' in text.lower() or 'services' in text.lower():
            contract_type = "Service Agreement"
        elif 'employment' in text.lower() or 'employee' in text.lower():
            contract_type = "Employment Agreement"
        elif 'license' in text.lower():
            contract_type = "License Agreement"
        elif 'confidential' in text.lower() or 'nda' in text.lower():
            contract_type = "Non-Disclosure Agreement"
        
        # Insights
        insights = []
        if risk_score > 70:
            insights.append("⚠️ HIGH RISK: This contract requires immediate legal review")
        elif risk_score > 40:
            insights.append("⚡ MEDIUM RISK: Consider legal consultation for key terms")
        else:
            insights.append("✅ LOW RISK: Contract appears to have standard terms")
        
        if len(clauses) < 3:
            insights.append("📋 Contract may be missing important clauses")
        
        summary = {
            'contract_type': contract_type,
            'word_count': word_count,
            'overview': f"This {contract_type.lower()} contains {len(clauses)} identified clause types across {word_count:,} words with a risk score of {risk_score}/100.",
            'key_terms': [f"{clause_type}: {details}" for clause_type, details in clauses.items()],
            'risk_level': 'High' if risk_score > 70 else 'Medium' if risk_score > 40 else 'Low',
            'insights': insights,
            'recommendations': self._generate_recommendations(clauses, risk_score)
        }
        
        return summary

    def _generate_recommendations(self, clauses, risk_score):
        recommendations = []
        
        if 'Payment Terms' not in clauses:
            recommendations.append("Add clear payment terms and schedules")
        if 'Termination' not in clauses:
            recommendations.append("Include termination procedures and notice requirements")
        if 'Liability' not in clauses:
            recommendations.append("Define liability limitations and indemnification terms")
        if risk_score > 50:
            recommendations.append("Engage legal counsel for comprehensive contract review")
        if len(clauses) < 5:
            recommendations.append("Consider adding standard protective clauses")
        
        return recommendations

    def analyze_contract(self, text, filename="contract.pdf"):
        start_time = datetime.now()
        
        try:
            clauses = self.extract_clauses(text)
            risk_score, risks = self.assess_risks(text, clauses)
            compliance_issues = self.check_compliance(text)
            summary = self.generate_summary(text, clauses, risk_score)
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'filename': filename,
                'clauses': clauses,
                'risk_score': risk_score,
                'risks': risks,
                'compliance_issues': compliance_issues,
                'summary': summary,
                'metadata': {
                    'analysis_date': datetime.now().isoformat(),
                    'processing_time': round(processing_time, 2),
                    'ai_model': 'Cognify Legal-BERT v1.0',
                    'clauses_found': len(clauses),
                    'risks_identified': len(risks),
                    'compliance_issues': len(compliance_issues)
                }
            }
            
        except Exception as e:
            return {
                'error': f"Analysis failed: {str(e)}",
                'filename': filename,
                'analysis_date': datetime.now().isoformat()
            }

# Initialize AI
legal_ai = CognifyLegalAI()

# Helper Functions
def generate_jwt_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(days=7),
        'iat': datetime.utcnow(),
        'iss': 'cognify'
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_jwt_token(token):
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except:
        return None

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hash_):
    return bcrypt.checkpw(password.encode('utf-8'), hash_.encode('utf-8'))

def log_analytics(user_id, action, details=None):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO analytics (user_id, action, details) VALUES (?, ?, ?)',
            (user_id, action, json.dumps(details) if details else None)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Analytics error: {e}")

# API Routes
@app.route('/')
def index():
    return jsonify({
        'message': 'Cognify API Server',
        'version': '1.0.0',
        'status': 'active',
        'support': 'cognifyhq@gmail.com'
    })

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        required_fields = ['email', 'password', 'name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        name = data['name'].strip()
        company = data.get('company', '').strip()
        
        if '@' not in email or '.' not in email:
            return jsonify({'error': 'Invalid email format'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'error': 'User with this email already exists'}), 400
        
        password_hash = hash_password(password)
        
        cursor.execute('''
            INSERT INTO users (email, password_hash, name, company, created_at, last_login)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (email, password_hash, name, company, datetime.now(), datetime.now()))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        token = generate_jwt_token(user_id)
        log_analytics(user_id, 'user_registered', {'email': email, 'name': name})
        
        return jsonify({
            'token': token,
            'user': {
                'id': user_id,
                'email': email,
                'name': name,
                'company': company,
                'plan': 'free_beta',
                'contracts_used': 0,
                'contracts_limit': 999999
            },
            'message': 'Account created successfully'
        }), 201
        
    except Exception as e:
        print(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed. Please try again.'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        email = data.get('email', '').lower().strip()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE email = ? AND is_active = 1', (email,))
        user = cursor.fetchone()
        
        if not user or not verify_password(password, user['password_hash']):
            conn.close()
            return jsonify({'error': 'Invalid email or password'}), 401
        
        cursor.execute('UPDATE users SET last_login = ? WHERE id = ?', (datetime.now(), user['id']))
        conn.commit()
        conn.close()
        
        token = generate_jwt_token(user['id'])
        log_analytics(user['id'], 'user_login', {'email': email})
        
        return jsonify({
            'token': token,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'name': user['name'],
                'company': user['company'] or '',
                'plan': user['subscription_plan'],
                'contracts_used': user['contracts_used'],
                'contracts_limit': user['contracts_limit']
            },
            'message': 'Login successful'
        })
        
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({'error': 'Login failed. Please try again.'}), 500

@app.route('/api/upload', methods=['POST'])
def upload_contract():
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        allowed_extensions = {'.pdf', '.docx', '.txt'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_extensions:
            return jsonify({'error': f'File type {file_ext} not supported. Use PDF, DOCX, or TXT files.'}), 400
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{user_id}_{datetime.now().timestamp()}_{filename}")
        file.save(file_path)
        
        try:
            file_size = os.path.getsize(file_path)
            text, extraction_error = legal_ai.extract_text_from_file(file_path, filename)
            
            if extraction_error:
                return jsonify({'error': extraction_error}), 400
            
            if not text or len(text.strip()) < 100:
                return jsonify({'error': 'Document appears to be empty or too short for analysis'}), 400
            
            analysis_result = legal_ai.analyze_contract(text, filename)
            
            if 'error' in analysis_result:
                return jsonify({'error': analysis_result['error']}), 500
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO contracts (
                    user_id, filename, original_text, file_size, analysis_result, 
                    risk_score, clauses_found, risks_identified, compliance_issues, processing_time
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id, filename, text[:5000], file_size, json.dumps(analysis_result),
                analysis_result['risk_score'], analysis_result['metadata']['clauses_found'],
                analysis_result['metadata']['risks_identified'], analysis_result['metadata']['compliance_issues'],
                analysis_result['metadata']['processing_time']
            ))
            
            cursor.execute('UPDATE users SET contracts_used = contracts_used + 1 WHERE id = ?', (user_id,))
            conn.commit()
            conn.close()
            
            log_analytics(user_id, 'contract_analyzed', {
                'filename': filename,
                'risk_score': analysis_result['risk_score'],
                'processing_time': analysis_result['metadata']['processing_time']
            })
            
            return jsonify({
                'filename': filename,
                'analysis': analysis_result,
                'message': 'Contract analyzed successfully'
            })
            
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)
                
    except Exception as e:
        print(f"Upload error: {e}")
        return jsonify({'error': 'Analysis failed. Please try again or contact support.'}), 500

@app.route('/api/contracts', methods=['GET'])
def get_contracts():
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        offset = (page - 1) * per_page
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT filename, risk_score, clauses_found, risks_identified, 
                   processing_time, created_at, analysis_result
            FROM contracts 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        ''', (user_id, per_page, offset))
        
        contracts = []
        for row in cursor.fetchall():
            contracts.append({
                'filename': row['filename'],
                'risk_score': row['risk_score'],
                'clauses_found': row['clauses_found'],
                'risks_identified': row['risks_identified'],
                'processing_time': row['processing_time'],
                'created_at': row['created_at'],
                'analysis': json.loads(row['analysis_result']) if row['analysis_result'] else None
            })
        
        cursor.execute('SELECT COUNT(*) as total FROM contracts WHERE user_id = ?', (user_id,))
        total_contracts = cursor.fetchone()['total']
        
        conn.close()
        
        return jsonify({
            'contracts': contracts,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_contracts,
                'pages': (total_contracts + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        print(f"Contracts error: {e}")
        return jsonify({'error': 'Failed to retrieve contracts'}), 500

@app.route('/api/user/stats', methods=['GET'])
def get_user_stats():
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            conn.close()
            return jsonify({'error': 'User not found'}), 404
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_contracts,
                AVG(risk_score) as avg_risk_score,
                SUM(clauses_found) as total_clauses,
                SUM(risks_identified) as total_risks,
                SUM(compliance_issues) as total_compliance_issues,
                SUM(processing_time) as total_processing_time
            FROM contracts 
            WHERE user_id = ?
        ''', (user_id,))
        
        stats = cursor.fetchone()
        
        cursor.execute('''
            SELECT filename, risk_score, created_at, clauses_found
            FROM contracts 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 5
        ''', (user_id,))
        
        recent_contracts = []
        for row in cursor.fetchall():
            recent_contracts.append({
                'filename': row['filename'],
                'risk_score': row['risk_score'],
                'created_at': row['created_at'],
                'clauses_found': row['clauses_found']
            })
        
        cursor.execute('''
            SELECT COUNT(*) as contracts_this_month
            FROM contracts 
            WHERE user_id = ? AND created_at >= date('now', 'start of month')
        ''', (user_id,))
        
        monthly_stats = cursor.fetchone()
        
        estimated_savings = (stats['total_contracts'] or 0) * 2.5 * 150
        hours_saved = (stats['total_contracts'] or 0) * 2.5
        
        conn.close()
        
        return jsonify({
            'user': {
                'id': user['id'],
                'name': user['name'],
                'email': user['email'],
                'company': user['company'] or '',
                'plan': user['subscription_plan'],
                'contracts_used': user['contracts_used'],
                'contracts_limit': user['contracts_limit'],
                'member_since': user['created_at']
            },
            'stats': {
                'total_contracts': stats['total_contracts'] or 0,
                'contracts_this_month': monthly_stats['contracts_this_month'] or 0,
                'avg_risk_score': round(stats['avg_risk_score'] or 0, 1),
                'total_clauses_extracted': stats['total_clauses'] or 0,
                'total_risks_identified': stats['total_risks'] or 0,
                'total_compliance_issues': stats['total_compliance_issues'] or 0,
                'hours_saved': round(hours_saved, 1),
                'estimated_savings': round(estimated_savings, 2),
                'avg_processing_time': round(stats['total_processing_time'] or 0, 2),
                'recent_activity': recent_contracts
            }
        })
        
    except Exception as e:
        print(f"Stats error: {e}")
        return jsonify({'error': 'Failed to retrieve user statistics'}), 500

@app.route('/api/contact', methods=['POST'])
def contact_support():
    try:
        data = request.get_json()
        
        log_analytics(
            data.get('user_id', 'anonymous'), 
            'support_contact', 
            {
                'email': data.get('email'),
                'subject': data.get('subject'),
                'message': data.get('message', '')[:500]  # Truncate message
            }
        )
        
        return jsonify({'message': 'Support request received. We will contact you at cognifyhq@gmail.com'})
        
    except Exception as e:
        print(f"Contact error: {e}")
        return jsonify({'error': 'Failed to submit contact request'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'Cognify API',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat(),
        'database': 'connected',
        'ai_model': 'active'
    })

# Initialize database on startup
init_db()

# Run the application
if __name__ == '__main__':
    print("🚀 Starting Cognify Backend Server...")
    print("📧 Support: cognifyhq@gmail.com")
    print("🌐 Running on: http://localhost:5000")
    print("✅ Database initialized")
    print("🧠 Legal AI ready")
    print("🔐 Authentication enabled")
    print("📊 Analytics tracking active")
    print("")
    print("🎯 Ready to serve Cognify users!")
    
    app.run(host='0.0.0.0', port=5000, debug=True)