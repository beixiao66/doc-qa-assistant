INSERT INTO users (username)
VALUES
    ('张三'),
    ('李四'),
    ('王五')
RETURNING id, username;

INSERT INTO conversations (user_id, title)
VALUES
    ((SELECT id FROM users WHERE username = '张三'), '图书馆和机房咨询'),
    ((SELECT id FROM users WHERE username = '张三'), '校园网问题'),
    ((SELECT id FROM users WHERE username = '李四'), '食堂咨询')
RETURNING id, user_id, title;

INSERT INTO qa_records
    (conversation_id, question, answer, source, score, status, answered_at)
VALUES
    (
        (SELECT id FROM conversations WHERE title = '图书馆和机房咨询'),
        '图书馆周末几点开门？',
        '周末 9:00–18:00 开放。出处：图书馆',
        '图书馆',
        14,
        'answered',
        NOW()
    ),
    (
        (SELECT id FROM conversations WHERE title = '图书馆和机房咨询'),
        '图书馆可以带饮料进去吗？',
        '资料中没有相关信息。',
        '图书馆',
        13,
        'insufficient_info',
        NOW()
    ),
    (
        (SELECT id FROM conversations WHERE title = '图书馆和机房咨询'),
        '机房电脑用什么账号登录？',
        NULL,
        '机房',
        16,
        'error',
        NULL
    ),
    (
        (SELECT id FROM conversations WHERE title = '校园网问题'),
        '校园网密码忘了怎么办？',
        '可通过学校信息门户重置密码。出处：校园网',
        '校园网',
        13,
        'answered',
        NOW()
    ),
    (
        (SELECT id FROM conversations WHERE title = '食堂咨询'),
        '今天食堂中午吃什么？',
        '资料中没有相关信息。',
        NULL,
        0,
        'no_match',
        NOW()
    )
RETURNING id, conversation_id, question, status;