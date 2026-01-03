import mysql.connector
import pandas as pd 

# MySQL database configuration
MYSQL_HOST = "192.168.137.9"  # Use only the hostname or IP address
MYSQL_PORT = 3306  # Specify the port separately
MYSQL_USER = "pwf"
MYSQL_PASSWORD = "JqYVmy5uPTzG"
MYSQL_DATABASE = "pwf"
MYSQL_TABLE = "order_details"

# Connect to MySQL database
def fetch_data_from_mysql():
    try:
        # Use the correct mysql.connector
        connection = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,  # Add the port here
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
        cursor = connection.cursor()

        # Fetch column names
        cursor.execute(f"DESCRIBE {MYSQL_TABLE}")
        columns = [column[0] for column in cursor.fetchall()]  # Extract column names

        # Fetch data from the table
        query = f"SELECT * FROM {MYSQL_TABLE}"
        cursor.execute(query)
        rows = cursor.fetchall()

        # Convert rows and columns into a DataFrame
        df = pd.DataFrame(rows, columns=columns)

        # Print the DataFrame
        print("Fetched Data from MySQL:")
        print(df)

        cursor.close()
        connection.close()

        return df  # Return DataFrame

    except mysql.connector.Error as err:  # Correct exception handling
        print(f"Error: {err}")
        return None

# Example usage within this file (just for reference)
if __name__ == "__main__":
    df = fetch_data_from_mysql()
    if df is not None:
        print("Dataframe fetched successfully.")