from sqlalchemy import MetaData, Table
from sqlalchemy.orm import sessionmaker

class ORMManager:
    def __init__(self, engine):
        self.engine = engine
        self.metadata = MetaData(bind=engine)
        self.metadata.reflect()
        self.Session = sessionmaker(bind=engine)

    def get_table(self, table_name):
        return Table(table_name, self.metadata, autoload_with=self.engine)

    def get_session(self):
        return self.Session()

    def reflect_tables(self):
        self.metadata.reflect()
