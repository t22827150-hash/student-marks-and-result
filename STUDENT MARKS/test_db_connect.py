import mysql.connector
from mysql.connector import Error
cfg={'host':'localhost','user':'root','password':'password','database':'student_results_db'}
try:
    conn=mysql.connector.connect(**cfg)
    print('CONNECTED', conn.is_connected())
    conn.close()
except Error as e:
    print('ERROR', e)
