import random
import time
import pymysql
import datetime
from dotenv import load_dotenv
import os
from pygame import mixer
mixer.init()
load_dotenv()

# --- [수정 1] 경로 설정 ---
# 이 스크립트 파일이 있는 실제 경로를 전역 변수로 찾음
script_dir = os.path.dirname(os.path.abspath(__file__))
# .wav 파일들의 절대 경로도 미리 만들어 둠
good_wav_path = os.path.join(script_dir, 'good.wav')
bad_wav_path = os.path.join(script_dir, 'bad.wav')
# ---

# MySQL 설정
HOST = os.getenv("HOST")
PORT = int(os.getenv("PORT"))
USER = os.getenv("USER")
PASSWD = os.getenv("PASSWD")
DB1 = os.getenv("DB1") #data
DB2 = os.getenv("DB2")

def wordLoad():
    words = []

    # --- [수정 2] word.txt 경로 수정 ---
    # 전역 변수 script_dir를 사용해 'data/word.txt'의 절대 경로를 만듦
    file_path = os.path.join(script_dir, 'data', 'word.txt')

    try:
        # 이렇게 절대 경로로 파일을 엶
        with open(file_path, 'r') as f:
            for word in f:
                words.append(word.strip())
    except FileNotFoundError:
        print(f"{file_path} 파일이 없습니다.") # 어디서 못 찾았는지 경로도 찍어줌
        exit()
    return words # (아까 있던 오타 'v' 제거함)

def getTime(start, end):
    exe_time = end - start
    exe_time = format(exe_time, ".3f")
    return exe_time

def game_run(words):
    input("Ready? Press Enter Key!")
    game_cnt = 1
    corr_cnt = 0

    start = time.time()
    while game_cnt <= 5:
        random.shuffle(words)
        que_word = random.choice(words)

        print()
        print("*Question # {}".format(game_cnt))
        print(que_word)

        input_word = input()
        print()

        # --- [수정 3] .wav 파일 경로 수정 ---
        if str(que_word).strip() == str(input_word).strip():
            mixer.music.load(good_wav_path) # 'good.wav' -> good_wav_path
            mixer.music.play()
            print("Pass!")
            corr_cnt += 1
        else:
            mixer.music.load(bad_wav_path) # 'bad.wav' -> bad_wav_path
            mixer.music.play()
            print("Wrong!")

        game_cnt += 1
        end = time.time()

    return corr_cnt, getTime(start, end)

def inputDB(corr_cnt, exe_time):
    try:
        conn = pymysql.connect(host=HOST, port=PORT, user=USER, passwd=PASSWD, db=DB1, charset='utf8')
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_records1(
                id INT AUTO_INCREMENT PRIMARY KEY,
                corr_cnt INT,
                record VARCHAR(255),
                regdate DATETIME
            )
        ''')

        cursor.execute(
            "INSERT INTO game_records1(corr_cnt, record, regdate) VALUES (%s, %s, %s)",
            (corr_cnt, exe_time, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        )

        conn.commit()
    except pymysql.MySQLError as err:
        print(f"DB Error: {err}")
    finally:
        if conn and conn.open:
            cursor.close()
            conn.close()

def getDB():
    try:
        conn = pymysql.connect(host=HOST, port=PORT, user=USER, passwd=PASSWD, db=DB1, charset='utf8')
        cursor = conn.cursor()

        print("랭킹\t정답수\t걸린시간\t\t게임일시")
        print("-" * 48)

        # cursor.execute("SELECT * FROM game_records1 ORDER BY corr_cnt DESC, record ASC LIMIT 10")
        # rows = cursor.fetchall()

        # for rank, row in enumerate(rows):
            # print("{0:^6}\t{1:^6}\t{2:^8} {3:^22}".format((rank + 1), row[1], row[2], row[3]))
        
        cursor.execute("SELECT * FROM game_records1 ORDER BY corr_cnt DESC, record ASC LIMIT 10")
        rows = cursor.fetchall()  # fetchall()을 사용하여 모든 결과를 가져옵니다.

        for rank, row in enumerate(rows):
            regdate = row[3].strftime('%Y-%m-%d %H:%M:%S')
            print("{0:^6}\t{1:^6}\t{2:^8} {3:^22}".format((rank + 1), row[1], row[2], regdate))

    except pymysql.MySQLError as err:
        print(f"DB Error: {err}")
    finally:
        if conn and conn.open:
            # [수정 4] getDB() 함수에서 cursor.close()가 빠져있어서 추가
            cursor.close()
            conn.close()

if __name__ == '__main__':
    words = wordLoad()
    corr_cnt, exe_time = game_run(words)

    inputDB(corr_cnt, exe_time)
    print("-" * 48)
    if corr_cnt >= 3:
        print("결과 : 합격")
    else:
        print("불합격")
    print("게임 시간 :", exe_time, "초", "정답 개수 : {}".format(corr_cnt))
    print("-" * 48)
    getDB()
    print("-" * 48)
    