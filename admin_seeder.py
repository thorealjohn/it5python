import mysql.connector
from datetime import datetime
import bcrypt

def create_admin_user():
    # Database connection configuration
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': '',  # Add your database password here
        'database': 'payroll'  # Your database name
    }

    try:
        # Connect to the database
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        # First, let's check the table structure for 'user' table
        cursor.execute("DESCRIBE user")
        columns = cursor.fetchall()
        print("'user' Table structure:")
        for column in columns:
            print(column)

        # Admin credentials
        email = "admin123@gmail.com"
        password = "adminadmin"

        # Hash the password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        # Check if admin already exists in 'user' table
        cursor.execute("SELECT user_id FROM user WHERE username = %s AND role = 'admin'", (email,))
        if cursor.fetchone():
            print("Admin user already exists in 'user' table!")
            return

        # Insert the admin user into 'user' table
        insert_query = """
        INSERT INTO user (username, password_hash, role, is_active, created_at)
        VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(insert_query, (
            email,
            hashed_password.decode('utf-8'),
            'admin',
            1,  # is_active
            datetime.now()
        ))

        # Commit the changes
        conn.commit()
        print("Admin user created successfully in 'user' table!")

    except mysql.connector.Error as err:
        print(f"Error: {err}")

    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()
            print("Database connection closed.")

if __name__ == "__main__":
    create_admin_user() 