#!/usr/bin/env python3
"""
Complete System Reset - Fresh Setup with College Emails
"""

import os
import sys
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models import db, User, Election, Candidate, Vote
from werkzeug.security import generate_password_hash
from app import create_app
app = create_app()

def main():
    print("🔄 COMPLETE SYSTEM RESET")
    print("=" * 60)
    
    with app.app_context():
        try:
            # Delete all existing data
            print("🗑️ Deleting all existing data...")
            Vote.query.delete()
            Candidate.query.delete()
            Election.query.delete()
            User.query.delete()
            db.session.commit()
            print("✅ All data deleted")
            
            # Create admin user
            print("\n🔑 Creating admin...")
            admin = User()
            admin.name = "System Administrator"
            admin.email = "admin@college.edu"
            admin.password_hash = generate_password_hash("admin123")
            admin.voter_id = "ADMIN001"
            admin.role = "admin"
            admin.verified = True
            admin.registration_date = datetime.now()
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin created: admin@college.edu")
            
            # Create 20 Indian students with college emails
            print("\n👥 Creating 20 Indian students...")
            indian_students = [
                {"name": "Rahul Sharma", "email": "rahul.sharma@college.edu"},
                {"name": "Priya Patel", "email": "priya.patel@college.edu"},
                {"name": "Amit Kumar", "email": "amit.kumar@college.edu"},
                {"name": "Sneha Reddy", "email": "sneha.reddy@college.edu"},
                {"name": "Vikram Singh", "email": "vikram.singh@college.edu"},
                {"name": "Anjali Gupta", "email": "anjali.gupta@college.edu"},
                {"name": "Rohit Sharma", "email": "rohit.sharma@college.edu"},
                {"name": "Kavita Nair", "email": "kavita.nair@college.edu"},
                {"name": "Arjun Verma", "email": "arjun.verma@college.edu"},
                {"name": "Divya Menon", "email": "divya.menon@college.edu"},
                {"name": "Pooja Joshi", "email": "pooja.joshi@college.edu"},
                {"name": "Karan Malhotra", "email": "karan.malhotra@college.edu"},
                {"name": "Neha Agarwal", "email": "neha.agarwal@college.edu"},
                {"name": "Ravi Choudhary", "email": "ravi.choudhary@college.edu"},
                {"name": "Meera Iyer", "email": "meera.iyer@college.edu"},
                {"name": "Aditya Rao", "email": "aditya.rao@college.edu"},
                {"name": "Suresh Kumar", "email": "suresh.kumar@college.edu"},
                {"name": "Anita Desai", "email": "anita.desai@college.edu"},
                {"name": "Vikas Mehra", "email": "vikas.mehra@college.edu"},
                {"name": "Pooja Nair", "email": "pooja.nair@college.edu"},
                {"name": "Ramesh Kumar", "email": "ramesh.kumar@college.edu"}
            ]
            
            for i, student in enumerate(indian_students, 1):
                user = User()
                user.name = student["name"]
                user.email = student["email"]
                user.password_hash = generate_password_hash("password123")
                user.voter_id = f"U{i:04d}"
                user.role = "voter"
                user.verified = True
                user.registration_date = datetime.now()
                db.session.add(user)
                
                if i <= 5:  # Show first 5
                    print(f"   ✅ Created: {student['name']} ({student['email']})")
            
            db.session.commit()
            print(f"✅ Created {len(indian_students)} students with college emails")
            
            # Create fresh election
            print("\n🗳️ Creating fresh election...")
            election = Election()
            election.title = "Student Council Election 2024"
            election.description = "Annual student council election for 2024-2025"
            election.status = "active"
            election.start_date = datetime.now()
            election.end_date = datetime.now() + timedelta(hours=24)
            election.max_votes_per_user = 1
            election.created_by = admin.id
            db.session.add(election)
            db.session.commit()
            print("✅ Election created: Student Council Election 2024")
            
            # Create 4 candidates
            print("\n👥 Creating candidates...")
            candidates_data = [
                {"name": "Rahul Gandhi", "party": "National Progressive", "symbol": "🔵"},
                {"name": "Priya Singh", "party": "Student Alliance", "symbol": "🟢"},
                {"name": "Amit Kumar", "party": "Development Front", "symbol": "🔴"},
                {"name": "Sneha Reddy", "party": "Independent", "symbol": "⚪"}
            ]
            
            for candidate_data in candidates_data:
                candidate = Candidate()
                candidate.name = candidate_data["name"]
                candidate.party = candidate_data["party"]
                candidate.symbol = candidate_data["symbol"]
                candidate.manifesto = "Working for student welfare and campus development"
                candidate.election_id = election.id
                db.session.add(candidate)
                print(f"   ✅ Added: {candidate_data['name']} ({candidate_data['party']}) {candidate_data['symbol']}")
            
            db.session.commit()
            print(f"✅ Created {len(candidates_data)} candidates")
            
            # Simulate voting (90% turnout)
            print("\n🗳️ Simulating voting...")
            users = User.query.filter_by(role='voter').all()
            candidates = Candidate.query.all()
            
            votes_cast = 0
            for user in users:
                if random.random() < 0.9:  # 90% turnout
                    candidate = random.choice(candidates)
                    vote = Vote(
                        user_id=user.id,
                        candidate_id=candidate.id,
                        election_id=election.id,
                        timestamp=datetime.now()
                    )
                    db.session.add(vote)
                    votes_cast += 1
            
            db.session.commit()
            print(f"✅ Simulated {votes_cast} votes out of {len(users)} ({(votes_cast/len(users)*100):.1f}% turnout)")
            
            # Finish election
            print("\n🏁 Finishing election...")
            election.status = "finished"
            election.end_date = datetime.now()
            db.session.commit()
            print("✅ Election finished")
            
            # Show results
            print("\n📊 ELECTION RESULTS")
            print("=" * 50)
            
            candidates = Candidate.query.all()
            results = []
            total_votes = 0
            
            for candidate in candidates:
                vote_count = Vote.query.filter_by(candidate_id=candidate.id).count()
                results.append({
                    'candidate': candidate,
                    'votes': vote_count
                })
                total_votes += vote_count
            
            results.sort(key=lambda x: x['votes'], reverse=True)
            
            for i, result in enumerate(results, 1):
                candidate = result['candidate']
                votes = result['votes']
                percentage = (votes / total_votes * 100) if total_votes > 0 else 0
                status = "🏆 WINNER" if i == 1 and votes > 0 else ""
                
                print(f"{i}. {candidate.name} ({candidate.party}) {candidate.symbol}")
                print(f"   Votes: {votes} ({percentage:.1f}%) {status}")
            
            print(f"\n📊 Total Votes: {total_votes}")
            print(f"👥 Turnout: {(votes_cast/len(users)*100):.1f}%")
            
            print("\n🎉 COMPLETE SYSTEM READY!")
            print("=" * 50)
            print("🌐 Login: http://127.0.0.1:5000/auth/login")
            print("🔑 Admin Credentials:")
            print("   Email: admin@college.edu")
            print("   Password: admin123")
            print("   Student ID: ADMIN001")
            print("\n👥 Student Credentials:")
            print("   Email: name@college.edu")
            print("   Password: password123")
            print("   Student IDs: U0001-U0020")
            print("\n🗳️ Election: Student Council Election 2024 (FINISHED)")
            print("📊 Results generated but NOT published")
            
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
