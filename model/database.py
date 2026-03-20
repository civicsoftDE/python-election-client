#!/usr/bin/env python3
import mysql.connector
from mysql.connector import Error
import os


class Database:
    def __init__(self, host='localhost', database='electdb', user='electuser', password=''):
        """
        Initialisiert die Datenbankverbindung.

        Args:
            host: Datenbank-Host (default: localhost)
            database: Datenbankname (default: electdb)
            user: Datenbank-Benutzer (default: electuser)
            password: Passwort (default: leer für Testumgebung)
        """
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
        self.cursor = None

    def connect(self):
        """Stellt die Verbindung zur Datenbank her."""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci',
                autocommit=False  # Wichtig für Transaktionen
            )

            if self.connection.is_connected():
                self.cursor = self.connection.cursor()
                print(f"✅ Verbunden mit MariaDB: {self.database}@{self.host}")
                return True

        except Error as e:
            print(f"❌ Datenbankverbindung fehlgeschlagen: {e}")
            return False

    def disconnect(self):
        """Trennt die Verbindung zur Datenbank."""
        if self.cursor:
            self.cursor.close()
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("🔌 Datenbankverbindung getrennt.")

    def execute_query(self, query, params=None, fetch=False):
        """
        Führt eine SQL-Abfrage aus.

        Args:
            query: SQL-Query String
            params: Tuple mit Parametern für Prepared Statements
            fetch: Wenn True, wird das Ergebnis zurückgegeben (SELECT)

        Returns:
            Bei fetch=True: Liste der Ergebnisse oder None
            Bei fetch=False: True bei Erfolg, False bei Fehler
        """
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)

            if fetch:
                result = self.cursor.fetchall()
                return result

            self.connection.commit()
            return True

        except Error as e:
            self.connection.rollback()
            print(f"❌ Query-Fehler: {e}")
            print(f"   Query: {query}")
            if params:
                print(f"   Params: {params}")
            return False

    def execute_query_one(self, query, params=None):
        """Führt eine Query aus und gibt nur den ersten Treffer zurück."""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)

            return self.cursor.fetchone()

        except Error as e:
            print(f"❌ Query-Fehler: {e}")
            return None

    def get_last_insert_id(self):
        """Gibt die letzte eingefügte ID zurück (nach INSERT)."""
        return self.cursor.lastrowid

    def __enter__(self):
        """Context Manager: with Database() as db:"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context Manager: Automatisches Disconnect."""
        self.disconnect()
