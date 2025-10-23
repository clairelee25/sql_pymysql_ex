import random
import time
import pymysql
import datetime
from dotenv import load_dotenv
import os
from pygame import mixer

mixer.init()
load_dotenv()

# --- 설정 ---
NUM_QUESTIONS = 5  # 만점 기준 (여기 값이 만점 조건)
BONUS_MULTIPLIER = 2  # 만점 보너스 배수

# 스크립트 경로/사운드 경로
script_dir = os.path.dirname(os.path.abspath(__file__))
good_wav_path = os.path.join(script_dir, 'good.wav')
bad_wav_path  = os.path.join(script_dir, 'bad.wav')

# MySQL 설정
HOST = os.getenv("HOST")
PORT = int(os.getenv("PORT"))  # ← 오타 수정: POST -> PORT
USER = os.getenv("USER")
PASSWD = os.getenv("PASSWD")
DB1 = os.getenv("DB1")
DB2 = os.getenv("DB2")
print(HOST, PORT, USER, PASSWD, DB1)

def wordLoad():
    words = []
    file_path = os.path.join(script_dir, 'data', 'word.txt')
    try:
        with open(file_path, 'r') as f:
            for word in f:
                words.append(word.strip())
    except FileNotFoundError:
        print(f"{file_path} 파일이 없습니다.")
        exit()
    return words

def getTime(start, end):
    exe_time = end - start
    exe_time = format(exe_time, ".3f")
    return exe_time

def game_run(words):
    input("Ready? Press Enter Key!")
    game_cnt = 1
    corr_cnt = 0

    start = time.time()
    while game_cnt <= NUM_QUESTIONS:
        random.shuffle(words)
        que_word = random.choice(words)

        print()
        print("*Question # {}".format(game_cnt))
        print(que_word)

        input_word = input()
        print()

        if str(que_word).strip() == str(input_word).strip():
            mixer.music.load(good_wav_path)
            mixer.music.play()
            print("Pass!")
            corr_cnt += 1
        else:
            mixer.music.load(bad_wav_path)
            mixer.music.play()
            print("Wrong!")

        game_cnt += 1
        end = time.time()

    return corr_cnt, getTime(start, end)

def calc_score(corr_cnt: int) -> int:
    """만점이면 2배 보너스 적용한 최종 점수 계산"""
    if corr_cnt == NUM_QUESTIONS:
        return corr_cnt * BONUS_MULTIPLIER
    return corr_cnt

def inputDB(corr_cnt, final_score, exe_time):
    conn = None
    cursor = None
    try:
        conn = pymysql.connect(host=HOST, port=PORT, user=USER, passwd=PASSWD, db=DB1, charset='utf8')
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_records1(
                id INT AUTO_INCREMENT PRIMARY KEY,
                corr_cnt INT,
                score INT,
                record VARCHAR(255),
                regdate DATETIME
            )
        ''')

        # 🔧 여기! score까지 함께 INSERT
        cursor.execute(
            "INSERT INTO game_records1(corr_cnt, score, record, regdate) VALUES (%s, %s, %s, %s)",
            (corr_cnt, final_score, exe_time, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        )

        conn.commit()
    except pymysql.MySQLError as err:
        print(f"DB Error: {err}")
    finally:
        if conn and conn.open:
            if cursor: cursor.close()
            conn.close()


def getDB():
    conn = None
    cursor = None
    try:
        conn = pymysql.connect(host=HOST, port=PORT, user=USER, passwd=PASSWD, db=DB1, charset='utf8')
        cursor = conn.cursor()

        print("-" * 48)

        cursor.execute("SELECT * FROM game_records1 ORDER BY COALESCE(score, 0) DESC, record ASC LIMIT 10")
        print("랭킹\t정답수\t점수\t걸린시간\t\t게임일시")
        print("-" * 48)
# row: (id, corr_cnt, score, record, regdate)

        rows = cursor.fetchall()

        for rank, row in enumerate(rows):
            # row: (id, corr_cnt(=최종점수), record, regdate)
            regdate = row[3].strftime('%Y-%m-%d %H:%M:%S') if isinstance(row[3], datetime.datetime) else str(row[3])
            print("{0:^6}\t{1:^6}\t{2:^8} {3:^22}".format((rank + 1), row[1], row[2], regdate))

    except pymysql.MySQLError as err:
        print(f"DB Error: {err}")
    finally:
        if conn and conn.open:
            if cursor: cursor.close()
            conn.close()

if __name__ == '__main__':
    words = wordLoad()
    corr_cnt, exe_time = game_run(words)

    final_score = calc_score(corr_cnt)
    inputDB(corr_cnt, final_score, exe_time)  # ← corr_cnt와 final_score 모두 전달


    print("-" * 48)
    # 안내 문구
    if corr_cnt == NUM_QUESTIONS:
        print(f"만점 축하! 보너스 적용: {corr_cnt} → {final_score}점")
    else:
        print(f"점수: {final_score}점 (정답 {corr_cnt}/{NUM_QUESTIONS})")

    if final_score >= 3:  # 합격 기준은 필요시 조정
        print("결과 : 합격")
    else:
        print("불합격")
    print("게임 시간 :", exe_time, "초")
    print("-" * 48)
    getDB()
    print("-" * 48)
