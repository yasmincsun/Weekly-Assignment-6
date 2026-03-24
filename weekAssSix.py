from pprint import pprint
import argparse
import pandas as pd
from pymongo import MongoClient

MONGO_AVAILABLE = True
EXCEL_PATH = ('WeeklyAssignment6_datasample.xlsx')


def normColumn(name: str) -> str:
	return name.strip().lower().replace(' ', '_').replace('#', 'num')


def loadSpreadsheet(path: str):
	df = pd.read_excel(path)
	df.columns = [normColumn(c) for c in df.columns]
	return df


def connectDatabase(uri: str = None):
	if not MONGO_AVAILABLE:
		return None
	client = MongoClient(uri, serverSelectionTimeoutMS=3000)
	return client


def insertRows(df, databaseClient=None, databaseName='weekAssSix', collectionName='tests'):
	docs = df.where(pd.notnull(df), None).to_dict(orient='records')
	inserted_ids = []
	if databaseClient:
		db = databaseClient[databaseName]
		coll = db[collectionName]
		try:
			res = coll.insert_many(docs)
			inserted_ids = list(res.inserted_ids)
		except Exception as e:
			print('Failed to insert into MongoDB:', e)
	else:
		print('MongoDB not available — running in dry-run mode. Documents to insert:')
		for d in docs:
			pprint(d)
	return inserted_ids


def printTests(df, owner: str):
	owner = str(owner)
	owner_col = 'test_owner'
	if owner_col in df.columns:
		mask = df[owner_col].astype(str).str.contains(owner, case=False, na=False)
	else:
		mask = df.apply(lambda row: row.astype(str).str.contains(owner, case=False, na=False).any(), axis=1)

	sub = df[mask]
	if sub.empty:
		print(f'No rows found for user "{owner}"')
		return

	for _, row in sub.iterrows():
		test_num = row.get('test_num')
		test_case = row.get('test_case')
		if test_num is None:
			for alt in ('testnum', 'test_number', 'test_#', 'test'):
				if alt in row.index:
					test_num = row.get(alt)
					break
		if test_case is None:
			for alt in ('testcase', 'test_case', 'test case'):
				if alt in row.index:
					test_case = row.get(alt)
					break

		print(f"test #: {test_num}\nTest Case: {test_case}\n")


def main():

	df = loadSpreadsheet(EXCEL_PATH)
	client = connectDatabase()


	insertRows(df, databaseClient=client)

	parser = argparse.ArgumentParser(description='Import XLSX rows into MongoDB and show tests by owner')
	parser.add_argument('--testOwner', '-o', help='Test Owner')
	args = parser.parse_args()

	print(f"\n--- Results for User \"{args.testOwner}\" ---")
	printTests(df, args.testOwner)


if __name__ == '__main__':
	main()
