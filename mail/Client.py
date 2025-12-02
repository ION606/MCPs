import email
from imaplib import IMAP4_SSL
from email.header import decode_header
import re


class FastMail:
	__fsinst = IMAP4_SSL('imap.fastmail.com', port=993, timeout=3000)

	def __init__(self, username, password):
		self.__fsinst.login(username, password)

	def __build_tree(self, raw_list, delimiter="/"):
		tree = {}
		for item in raw_list:
			# last element is the mailbox path, strip trailing and leading quotes/apostrophes
			path = item[-1].strip("'\"")

			# split by delimiter
			parts = path.split(delimiter)
			node = tree

			for part in parts:
				if not 'children' in node:
					node['children'] = {}

				if part not in node['children']:
					node['children'][part] = {}

				node = node['children'][part]

		return tree

	def parse_fetch_response(self, raw_bytes: bytes):
		metadata_bytes, message_bytes = raw_bytes
		meta_str = metadata_bytes.decode('utf-8', errors='replace')

		# 1) extract the sequence number
		seq_match = re.match(r'^(\d+)\s+', meta_str)
		seq_num = seq_match.group(1) if seq_match else None

		# 2) extract UID
		uid_match = re.search(r'\bUID\s+(\d+)', meta_str)
		uid = uid_match.group(1) if uid_match else None

		# 3) you might want flags, size, other parts too — add more regex as needed
		return {
			"sequence_number": seq_num,
			"uid": uid,
			"raw_message_bytes": message_bytes
		}

#

	def parse_email_message(self, message_bytes: bytes):
		msg = email.message_from_bytes(message_bytes)

		# decode subject
		subj, encoding = decode_header(msg.get("Subject", ""))[0]
		if isinstance(subj, bytes):
			subj = subj.decode(encoding or 'utf-8', errors='replace')

		# from, date etc
		from_ = msg.get("From")
		date = msg.get("Date")

		# body extraction (text/plain fallback)
		body = None
		if msg.is_multipart():
			for part in msg.walk():
				ctype = part.get_content_type()
				disp = str(part.get("Content-Disposition"))
				if ctype == "text/plain" and "attachment" not in disp:
					body = part.get_payload(decode=True).decode(
						part.get_content_charset() or 'utf-8', errors='replace')
					break
		else:
			body = msg.get_payload(decode=True).decode(
				msg.get_content_charset() or 'utf-8', errors='replace')

		return {
			"subject": subj,
			"from": from_,
			"date": date,
			"body": body
		}

	# not hidden (wow)

	def getMailBoxes(self):
		boxDict = dict()
		status, mailboxes = self.__fsinst.list()

		if status == 'OK':
			boxDict = self.__build_tree(str(m).split(" ")
			                            for m in mailboxes if m is not None)

			fullDict = {};
   
			for box in boxDict['children']:
				fullDict[box] = boxDict['children'][box]
				try:
					self.__fsinst.select(box, True)
     
					s2, [unread] = self.__fsinst.uid('SEARCH', "UNSEEN")

					if s2 == "OK" and len(unread) > 0:
						fullDict[box]['unread_ids'] = unread.decode().split(' ')
					else:
						fullDict[box]['unread_ids'] = []

					self.__fsinst.unselect()
				except Exception as e:
					print("UNREAD ERROR:", e)
					fullDict[box]['unread_ids'] = []
		else:
			print("Failed to list mailboxes:", status, mailboxes)
			return {}

		return fullDict

#

	def getMailFromBox(self, box, query="ALL", start=0, limit=25):
		self.__fsinst.select(box)

		# search all messages
		status, data = self.__fsinst.uid('SEARCH', query)
		if status != 'OK':
			raise Exception("Search failed")

		# list of bytes like [b'1', b'2', b'3', ...]
		end = start + limit
		uidsAll = [s.decode() for s in data[0].split()]
		uids = uidsAll[start:end]
		emails = []

		if not len(uids):
			print("No messages found")
		else:
			uid_set = ','.join(uids)  # “1,2,3,...”
			print(uid_set)

			status, fetch_data = self.__fsinst.uid(
				'FETCH', uid_set, '(UID FLAGS BODY.PEEK[HEADER.FIELDS (DATE FROM SUBJECT)])')

			if status != 'OK':
				raise Exception("Fetch failed")

			# parse each fetched part
			for resp in fetch_data:
				if not isinstance(resp, tuple):
					continue

				msg = email.message_from_bytes(resp[1])
				subj, enc = decode_header(msg["Subject"])[0]

				if isinstance(subj, bytes):
					subj = subj.decode(enc or 'utf-8', errors='replace')

				match = re.search(r'\bUID\s+(\d+)', str(resp[0]))
				o = {
					"UID": match.group(1) if match else "unknown",
					"From": msg.get("From"),
					"Subject": subj,
					"Date": msg.get("Date")
				}

				emails.append(o)

		return {
			'limit': len(uidsAll),
			'cursor_pos': end,
			'emails': emails,
		}

#

	def getEmail(self, box, uid: str):
		self.__fsinst.select(box)
		status, [data, *_] = self.__fsinst.fetch(uid, '(UID RFC822)')

		if status != 'OK':
			raise Exception("Email fetch failed")

		parsed1 = self.parse_fetch_response(data)
		parsed2 = self.parse_email_message(parsed1["raw_message_bytes"])

		return {
			'metadata': parsed1,
			'content': parsed2
		}
