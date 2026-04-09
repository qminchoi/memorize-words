import json
import os
import uuid
from datetime import datetime, timedelta
import random
import streamlit as st

# 데이터 파일 경로
VOCAB_FILE = "vocab.json"

# Leitner 상자별 복습 주기 (일 단위)
REVIEW_INTERVALS = {
    1: 1,      # Box 1: 매일
    2: 2,      # Box 2: 2일마다
    3: 4,      # Box 3: 4일마다
    4: 8,      # Box 4: 8일마다
    5: 15      # Box 5: 15일마다
}

def load_vocab():
    """vocab.json에서 단어 목록을 불러옵니다."""
    if not os.path.exists(VOCAB_FILE):
        return []
    
    try:
        with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_vocab(vocab_list):
    """단어 목록을 vocab.json에 저장합니다."""
    try:
        with open(VOCAB_FILE, 'w', encoding='utf-8') as f:
            json.dump(vocab_list, f, ensure_ascii=False, indent=2)
        return True
    except IOError as e:
        st.error(f"파일 저장 실패: {e}")
        return False

def get_next_review_time(box):
    """현재 box에 따른 다음 복습 시간을 계산합니다."""
    interval = REVIEW_INTERVALS.get(box, 1)
    next_time = datetime.now() + timedelta(days=interval)
    return next_time.isoformat()

def add_word(word, meaning, example):
    """새 단어를 추가합니다."""
    vocab_list = load_vocab()
    
    # 중복 확인
    if any(item['word'].lower() == word.lower() for item in vocab_list):
        st.error(f"'{word}'는 이미 존재합니다.")
        return
    
    new_word = {
        'id': str(uuid.uuid4()),
        'word': word,
        'meaning': meaning,
        'example': example if example else None,
        'box': 1,
        'created_at': datetime.now().isoformat(),
        'last_review': None,
        'next_review': get_next_review_time(1),
        'correct_streak': 0,
        'wrong_streak': 0
    }
    
    vocab_list.append(new_word)
    
    if save_vocab(vocab_list):
        st.success(f"'{word}'가 추가되었습니다!")

def list_all_words():
    """모든 단어를 표시합니다."""
    vocab_list = load_vocab()
    
    if not vocab_list:
        st.info("저장된 단어가 없습니다.")
        return
    
    # Box별로 정렬
    vocab_list_sorted = sorted(vocab_list, key=lambda x: x['box'], reverse=True)
    
    st.subheader(f"전체 단어 목록 ({len(vocab_list)}개)")
    
    for word_item in vocab_list_sorted:
        with st.expander(f"{word_item['word']} ({'■' * word_item['box'] + '□' * (5 - word_item['box'])})"):
            st.write(f"**뜻:** {word_item['meaning']}")
            if word_item.get('example'):
                st.write(f"**예문:** {word_item['example']}")
            st.write(f"**Box:** {word_item['box']} | 정답: {word_item['correct_streak']} | 오답: {word_item['wrong_streak']}")

def list_review_due():
    """오늘 복습할 단어를 표시합니다."""
    vocab_list = load_vocab()
    
    if not vocab_list:
        st.info("저장된 단어가 없습니다.")
        return
    
    now = datetime.now()
    review_due = []
    
    for item in vocab_list:
        next_review = datetime.fromisoformat(item['next_review']) if item['next_review'] else None
        if next_review and next_review <= now:
            review_due.append(item)
    
    if not review_due:
        st.info("오늘 복습할 단어가 없습니다.")
        total_count = len(vocab_list)
        st.write(f"(총 {total_count}개 단어, 모두 복습했거나 아직 복습 시간이 아닙니다.)")
        return
    
    st.subheader(f"오늘 복습할 단어 ({len(review_due)}개)")
    
    for word_item in review_due:
        st.write(f"• {word_item['word']} ({'■' * word_item['box'] + '□' * (5 - word_item['box'])})")

def quiz():
    """퀴즈 모드를 시작합니다."""
    vocab_list = load_vocab()
    
    if not vocab_list:
        st.error("저장된 단어가 없습니다.")
        return
    
    now = datetime.now()
    review_due = []
    
    for item in vocab_list:
        next_review = datetime.fromisoformat(item['next_review']) if item['next_review'] else None
        if next_review and next_review <= now:
            review_due.append(item)
    
    if not review_due:
        st.warning("오늘 복습할 단어가 없습니다.")
        return
    
    # 무작위로 섞기
    random.shuffle(review_due)
    
    if 'quiz_index' not in st.session_state:
        st.session_state.quiz_index = 0
        st.session_state.correct_count = 0
        st.session_state.quiz_words = review_due
    
    quiz_words = st.session_state.quiz_words
    current_index = st.session_state.quiz_index
    
    if current_index >= len(quiz_words):
        st.success(f"퀴즈 완료! {st.session_state.correct_count}/{len(quiz_words)} 정답")
        if st.button("다시 시작"):
            del st.session_state.quiz_index
            del st.session_state.correct_count
            del st.session_state.quiz_words
            st.rerun()
        return
    
    word_item = quiz_words[current_index]
    
    st.subheader(f"퀴즈 [{current_index + 1}/{len(quiz_words)}]")
    st.write(f"단어: **{word_item['word']}**")
    
    user_answer = st.text_input("뜻을 입력하세요:", key=f"answer_{current_index}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("제출", key=f"submit_{current_index}"):
            correct_meaning = word_item['meaning'].lower()
            user_answer_lower = user_answer.lower()
            
            if user_answer_lower == correct_meaning or correct_meaning in user_answer_lower:
                st.success(f"✓ 정답입니다! (뜻: {word_item['meaning']})")
                
                # Box 레벨 업
                word_item['box'] = min(word_item['box'] + 1, 5)
                word_item['correct_streak'] += 1
                word_item['wrong_streak'] = 0
                st.session_state.correct_count += 1
            else:
                st.error(f"✗ 오답입니다. (정답: {word_item['meaning']})")
                
                # Box 1로 리셋
                word_item['box'] = 1
                word_item['wrong_streak'] += 1
                word_item['correct_streak'] = 0
            
            # 복습 정보 업데이트
            word_item['last_review'] = datetime.now().isoformat()
            word_item['next_review'] = get_next_review_time(word_item['box'])
            
            save_vocab(vocab_list)
            
            st.session_state.quiz_index += 1
            st.rerun()
    
    with col2:
        if st.button("다음으로 넘어가기", key=f"skip_{current_index}"):
            # Box 1로 리셋 (오답 처리)
            word_item['box'] = 1
            word_item['wrong_streak'] += 1
            word_item['correct_streak'] = 0
            word_item['last_review'] = datetime.now().isoformat()
            word_item['next_review'] = get_next_review_time(word_item['box'])
            
            save_vocab(vocab_list)
            
            st.session_state.quiz_index += 1
            st.rerun()

def delete_word(word_id):
    """단어를 삭제합니다."""
    vocab_list = load_vocab()
    
    vocab_list = [item for item in vocab_list if item['id'] != word_id]
    
    if save_vocab(vocab_list):
        st.success("단어가 삭제되었습니다!")

def main():
    """메인 Streamlit 앱"""
    st.title("🎓 Leitner 영어 단어 암기 앱")
    st.markdown("---")
    
    # 메뉴 선택
    menu = st.sidebar.selectbox(
        "메뉴 선택",
        ["단어 추가", "전체 단어 보기", "오늘 복습할 단어 보기", "퀴즈 시작", "단어 삭제"]
    )
    
    if menu == "단어 추가":
        st.header("단어 추가")
        
        with st.form("add_word_form"):
            word = st.text_input("영어 단어")
            meaning = st.text_input("한글 의미")
            example = st.text_input("예문 (선택사항)")
            
            submitted = st.form_submit_button("추가")
            
            if submitted:
                if word and meaning:
                    add_word(word, meaning, example)
                else:
                    st.error("단어와 의미는 필수입니다.")
    
    elif menu == "전체 단어 보기":
        list_all_words()
    
    elif menu == "오늘 복습할 단어 보기":
        list_review_due()
    
    elif menu == "퀴즈 시작":
        quiz()
    
    elif menu == "단어 삭제":
        st.header("단어 삭제")
        
        vocab_list = load_vocab()
        
        if not vocab_list:
            st.info("저장된 단어가 없습니다.")
        else:
            word_options = [f"{item['word']} ({item['id'][:8]})" for item in vocab_list]
            selected_word = st.selectbox("삭제할 단어 선택", word_options)
            
            if st.button("삭제"):
                word_id = vocab_list[word_options.index(selected_word)]['id']
                delete_word(word_id)
                st.rerun()

if __name__ == "__main__":
    main()
        
    except Exception as e:
        print(f"✗ 오류 발생: {e}")

def list_review_due():
    """오늘 복습할 단어를 표시합니다."""
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("오늘 복습할 단어")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    vocab_list = load_vocab()
    
    if not vocab_list:
        print("저장된 단어가 없습니다.")
        return
    
    now = datetime.now()
    review_due = []
    
    for item in vocab_list:
        next_review = datetime.fromisoformat(item['next_review']) if item['next_review'] else None
        if next_review and next_review <= now:
            review_due.append(item)
    
    if not review_due:
        print("오늘 복습할 단어가 없습니다.")
        total_count = len([v for v in vocab_list if not v.get('done', False)])
        print(f"(총 {total_count}개 단어, 모두 복습했거나 아직 복습 시간이 아닙니다.)")
        return
    
    print(f"복습 대상: {len(review_due)}개\n")
    for i, word_item in enumerate(review_due, 1):
        print(f"{i}. {format_word_display(word_item)}")
    
    print(f"\n복습이 남은 단어: {len(review_due)}개")

def quiz():
    """퀴즈 모드를 시작합니다."""
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("퀴즈 모드")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    vocab_list = load_vocab()
    
    if not vocab_list:
        print("저장된 단어가 없습니다.")
        return
    
    now = datetime.now()
    review_due = []
    
    for item in vocab_list:
        next_review = datetime.fromisoformat(item['next_review']) if item['next_review'] else None
        if next_review and next_review <= now:
            review_due.append(item)
    
    if not review_due:
        print("오늘 복습할 단어가 없습니다.")
        return
    
    # 무작위로 섞기
    random.shuffle(review_due)
    
    correct_count = 0
    total_count = len(review_due)
    
    for i, word_item in enumerate(review_due, 1):
        print(f"\n[{i}/{total_count}] 다음 단어의 뜻을 맞혀보세요.")
        print(f"단어: {word_item['word']}")
        
        user_answer = input("뜻을 입력하세요: ").strip()
        
        correct_meaning = word_item['meaning'].lower()
        user_answer_lower = user_answer.lower()
        
        if user_answer_lower == correct_meaning or correct_meaning in user_answer_lower:
            print(f"✓ 정답입니다! (뜻: {word_item['meaning']})")
            
            # Box 레벨 업
            word_item['box'] = min(word_item['box'] + 1, 5)
            word_item['correct_streak'] += 1
            word_item['wrong_streak'] = 0
            correct_count += 1
        else:
            print(f"✗ 오답입니다. (정답: {word_item['meaning']})")
            
            # Box 1로 리셋
            word_item['box'] = 1
            word_item['wrong_streak'] += 1
            word_item['correct_streak'] = 0
        
        # 복습 정보 업데이트
        word_item['last_review'] = datetime.now().isoformat()
        word_item['next_review'] = get_next_review_time(word_item['box'])
    
    if save_vocab(vocab_list):
        print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"퀴즈 결과: {correct_count}/{total_count} 정답")
        print(f"정답률: {correct_count*100//total_count}%")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

def delete_word():
    """단어를 삭제합니다."""
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("단어 삭제")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    vocab_list = load_vocab()
    
    if not vocab_list:
        print("저장된 단어가 없습니다.")
        return
    
    print("삭제할 단어를 선택하세요:\n")
    for i, item in enumerate(vocab_list, 1):
        print(f"{i}. {format_word_display(item, include_answer=False)}")
    
    try:
        choice = int(input("\n번호를 입력하세요 (0=취소): "))
        
        if choice == 0:
            print("취소했습니다.")
            return
        
        if 1 <= choice <= len(vocab_list):
            deleted = vocab_list.pop(choice - 1)
            if save_vocab(vocab_list):
                print(f"✓ '{deleted['word']}'가 삭제되었습니다.")
        else:
            print("✗ 잘못된 번호입니다.")
    
    except ValueError:
        print("✗ 숫자를 입력해주세요.")

def list_all_words():
    """모든 단어를 표시합니다."""
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("전체 단어 목록")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    vocab_list = load_vocab()
    
    if not vocab_list:
        print("저장된 단어가 없습니다.")
        return
    
    # Box별로 정렬
    vocab_list_sorted = sorted(vocab_list, key=lambda x: x['box'], reverse=True)
    
    print(f"총 {len(vocab_list)}개 단어\n")
    for word_item in vocab_list_sorted:
        print(format_word_display(word_item, include_answer=True))
        print()

def main():
    """메인 메뉴를 표시하고 사용자 입력을 처리합니다."""
    print("\n★ Leitner 영어 단어 암기 앱에 오신 것을 환영합니다! ★\n")
    
    while True:
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("메뉴")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("1. 단어 추가")
        print("2. 전체 단어 보기")
        print("3. 오늘 복습할 단어 보기")
        print("4. 퀴즈 시작")
        print("5. 단어 삭제")
        print("0. 종료")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        try:
            choice = input("선택하세요 (0-5): ").strip()
            
            if choice == '1':
                add_word()
            elif choice == '2':
                list_all_words()
            elif choice == '3':
                list_review_due()
            elif choice == '4':
                quiz()
            elif choice == '5':
                delete_word()
            elif choice == '0':
                print("\n프로그램을 종료합니다. 열심히 공부하세요! 👋\n")
                break
            else:
                print("✗ 잘못된 선택입니다. (0-5만 입력 가능)")
        
        except KeyboardInterrupt:
            print("\n\n프로그램을 종료합니다.\n")
            break
        except Exception as e:
            print(f"✗ 오류 발생: {e}")

if __name__ == "__main__":
    main()
