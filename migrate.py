"""
Database Migration Script for Memory System
Run this ONCE to add new tables and columns to your existing database
"""

from app import app, db
from sqlalchemy import text

def migrate_database():
    """Add new memory system tables and columns"""
    
    with app.app_context():
        print("🔄 Starting database migration...")
        print("=" * 60)
        
        try:
            # Step 1: Add new columns to existing tables
            print("\n📝 Step 1: Adding new columns to existing tables...")
            
            # Add columns to Conversation table
            try:
                db.session.execute(text("""
                    ALTER TABLE conversations 
                    ADD COLUMN IF NOT EXISTS context_used BOOLEAN DEFAULT FALSE
                """))
                db.session.execute(text("""
                    ALTER TABLE conversations 
                    ADD COLUMN IF NOT EXISTS memory_referenced BOOLEAN DEFAULT FALSE
                """))
                print("   ✅ Added columns to Conversation table")
            except Exception as e:
                print(f"   ℹ️  Conversation columns might already exist: {str(e)}")
            
            # Add columns to UserStats table
            try:
                db.session.execute(text("""
                    ALTER TABLE user_stats 
                    ADD COLUMN IF NOT EXISTS goals_completed INTEGER DEFAULT 0
                """))
                db.session.execute(text("""
                    ALTER TABLE user_stats 
                    ADD COLUMN IF NOT EXISTS insights_generated INTEGER DEFAULT 0
                """))
                print("   ✅ Added columns to UserStats table")
            except Exception as e:
                print(f"   ℹ️  UserStats columns might already exist: {str(e)}")
            
            # Add columns to UserProfile table
            try:
                db.session.execute(text("""
                    ALTER TABLE user_profiles 
                    ADD COLUMN IF NOT EXISTS industry VARCHAR(100)
                """))
                db.session.execute(text("""
                    ALTER TABLE user_profiles 
                    ADD COLUMN IF NOT EXISTS company_size_preference VARCHAR(50)
                """))
                db.session.execute(text("""
                    ALTER TABLE user_profiles 
                    ADD COLUMN IF NOT EXISTS remote_preference VARCHAR(50)
                """))
                db.session.execute(text("""
                    ALTER TABLE user_profiles 
                    ADD COLUMN IF NOT EXISTS salary_expectation VARCHAR(100)
                """))
                print("   ✅ Added columns to UserProfile table")
            except Exception as e:
                print(f"   ℹ️  UserProfile columns might already exist: {str(e)}")
            
            # Add column to Goal table
            try:
                db.session.execute(text("""
                    ALTER TABLE goals 
                    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                """))
                print("   ✅ Added columns to Goal table")
            except Exception as e:
                print(f"   ℹ️  Goal columns might already exist: {str(e)}")
            
            db.session.commit()
            
            # Step 2: Create new memory system tables
            print("\n📝 Step 2: Creating new memory system tables...")
            
            db.create_all()
            print("   ✅ Created all new tables (conversation_memory, user_insights, context_snapshots)")
            
            # Step 3: Verify tables exist
            print("\n📝 Step 3: Verifying tables...")
            
            result = db.session.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            
            tables = [row[0] for row in result]
            
            print("\n   📋 Existing tables:")
            for table in tables:
                print(f"      • {table}")
            
            # Check for new tables
            new_tables = ['conversation_memory', 'user_insights', 'context_snapshots']
            missing_tables = [t for t in new_tables if t not in tables]
            
            if missing_tables:
                print(f"\n   ⚠️  Missing tables: {missing_tables}")
                print("   💡 These should be created by db.create_all()")
            else:
                print("\n   ✅ All memory system tables are present!")
            
            print("\n" + "=" * 60)
            print("✅ Migration completed successfully!")
            print("=" * 60)
            
            print("\n📊 Summary:")
            print(f"   • Modified tables: conversations, user_stats, user_profiles, goals")
            print(f"   • New tables: conversation_memory, user_insights, context_snapshots")
            print(f"   • Total tables: {len(tables)}")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Migration error: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            return False


def rollback_migration():
    """Rollback migration (use with caution - this will drop new tables!)"""
    
    print("\n⚠️  WARNING: This will remove all memory system data!")
    confirm = input("Type 'YES' to confirm rollback: ")
    
    if confirm != 'YES':
        print("❌ Rollback cancelled")
        return
    
    with app.app_context():
        try:
            print("\n🔄 Rolling back migration...")
            
            # Drop new tables
            db.session.execute(text("DROP TABLE IF EXISTS context_snapshots CASCADE"))
            db.session.execute(text("DROP TABLE IF EXISTS user_insights CASCADE"))
            db.session.execute(text("DROP TABLE IF EXISTS conversation_memory CASCADE"))
            
            # Remove new columns (optional - uncomment if needed)
            # db.session.execute(text("ALTER TABLE conversations DROP COLUMN IF EXISTS context_used"))
            # db.session.execute(text("ALTER TABLE conversations DROP COLUMN IF EXISTS memory_referenced"))
            # db.session.execute(text("ALTER TABLE user_stats DROP COLUMN IF EXISTS goals_completed"))
            # db.session.execute(text("ALTER TABLE user_stats DROP COLUMN IF EXISTS insights_generated"))
            
            db.session.commit()
            
            print("✅ Rollback completed")
            
        except Exception as e:
            print(f"❌ Rollback error: {str(e)}")
            db.session.rollback()


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🧠 CAREER COSMOS - Memory System Migration")
    print("=" * 60)
    
    print("\nOptions:")
    print("1. Migrate (add new tables and columns)")
    print("2. Rollback (remove new tables)")
    print("3. Exit")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == '1':
        success = migrate_database()
        if success:
            print("\n🎉 You can now use the memory system!")
            print("\nNext steps:")
            print("1. Update utils/ai_handler.py with enhanced version")
            print("2. Add memory API routes to app.py")
            print("3. Test with: python app.py")
    elif choice == '2':
        rollback_migration()
    else:
        print("\n👋 Migration cancelled")