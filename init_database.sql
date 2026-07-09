-- Enable pgvector extension for embedding similarity search
create extension if not exists vector;

-- 1. User Profiles Table
create table if not exists user_profiles (
    id uuid primary key default gen_random_uuid(),
    user_code text unique not null,
    display_name text,
    level text default 'B1_beginner',
    goal text default 'TOEIC_foundation',
    preferred_language text default 'vi_en',
    auth_user_id text unique,
    password_hash text,
    created_at timestamptz default now()
);

-- Seed default user (password: lab_bot_123)
insert into user_profiles (user_code, display_name, level, goal, password_hash)
values ('family_user_01', 'Family User 01', 'B1_beginner', 'TOEIC_foundation', '$2b$12$kMgZvJn8QOoAToVUZmrdluLfch0g5wipTM7fC5ZtxYhdQnQyAADOi')
on conflict (user_code) do nothing;

-- 2. Documents Table
create table if not exists documents (
    id uuid primary key default gen_random_uuid(),
    owner_type text not null check (owner_type in ('system', 'user')),
    user_id text,
    title text not null,
    source_type text not null check (source_type in ('open_source', 'user_upload', 'synthetic', 'manual')),
    file_url text,
    license text,
    attribution text,
    level text,
    skill text,
    toeic_part text,
    status text default 'ready' check (status in ('processing', 'ready', 'failed')),
    created_at timestamptz default now()
);

-- 3. Chunks Table
create table if not exists chunks (
    id uuid primary key default gen_random_uuid(),
    document_id uuid references documents(id) on delete cascade,
    owner_type text not null check (owner_type in ('system', 'user')),
    user_id text,
    chunk_text text not null,
    chunk_index int,
    level text,
    skill text,
    toeic_part text,
    tags text[],
    embedding vector(384),
    created_at timestamptz default now()
);

-- Basic Indexes for Chunks
create index if not exists idx_chunks_document_id on chunks(document_id);
create index if not exists idx_chunks_owner_type on chunks(owner_type);
create index if not exists idx_chunks_user_id on chunks(user_id);
create index if not exists idx_chunks_skill on chunks(skill);
create index if not exists idx_chunks_toeic_part on chunks(toeic_part);

-- Vector Index for Similarity Search
create index if not exists idx_chunks_embedding
on chunks
using ivfflat (embedding vector_cosine_ops)
with (lists = 100);

-- 4. Sessions Table (cầu nối user_profile ↔ chat_history)
create table if not exists sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references user_profiles(id) on delete cascade,
    title text default 'Trò chuyện mới',
    summary text,
    state jsonb default '{}',
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- 5. Chat History Table (liên kết user qua sessions, không chứa user_id trực tiếp)
create table if not exists chat_history (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references sessions(id) on delete cascade,
    input_type text not null check (input_type in ('text', 'image', 'pdf', 'audio')),
    question text,
    extracted_text text,
    answer jsonb,
    skill text,
    toeic_part text,
    answer_mode text,
    retrieved_chunks jsonb,
    created_at timestamptz default now()
);

create index if not exists idx_chat_history_session_id on chat_history(session_id);

-- 5. Learning Memory Table
create table if not exists learning_memory (
    id uuid primary key default gen_random_uuid(),
    user_id text not null,
    memory_type text not null check (memory_type in ('grammar_error', 'vocabulary', 'weak_skill', 'preference', 'speaking_error')),
    content jsonb not null,
    importance int default 1,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- 6. RPC Function for Vector Search
create or replace function match_chunks(
    query_embedding vector(384),
    match_count int default 5,
    filter_owner_type text default null,
    filter_user_id text default null,
    filter_document_id uuid default null,
    filter_skill text default null,
    filter_toeic_part text default null
)
returns table (
    id uuid,
    document_id uuid,
    chunk_text text,
    owner_type text,
    user_id text,
    level text,
    skill text,
    toeic_part text,
    tags text[],
    similarity float
)
language sql stable
as $$
select
    chunks.id,
    chunks.document_id,
    chunks.chunk_text,
    chunks.owner_type,
    chunks.user_id,
    chunks.level,
    chunks.skill,
    chunks.toeic_part,
    chunks.tags,
    1 - (chunks.embedding <=> query_embedding) as similarity
from chunks
where
    (filter_owner_type is null or chunks.owner_type = filter_owner_type)
    and (filter_user_id is null or chunks.user_id = filter_user_id)
    and (filter_document_id is null or chunks.document_id = filter_document_id)
    and (filter_skill is null or chunks.skill = filter_skill)
    and (filter_toeic_part is null or chunks.toeic_part = filter_toeic_part)
order by chunks.embedding <=> query_embedding
limit match_count;
$$;

-- 7. Quizzes Table
create table if not exists quizzes (
    id uuid primary key default gen_random_uuid(),
    user_id text,
    title text not null,
    part_type text not null check (part_type in ('5', '6', 'both')),
    num_questions int not null,
    source_image_url text,
    created_at timestamptz default now()
);

-- 8. Quiz Questions Table
create table if not exists quiz_questions (
    id uuid primary key default gen_random_uuid(),
    quiz_id uuid references quizzes(id) on delete cascade,
    question_number int not null,
    question_text text not null,
    options jsonb not null,
    correct_answer text not null,
    part_type text not null check (part_type in ('5', '6')),
    created_at timestamptz default now()
);

create index if not exists idx_quizzes_user_id on quizzes(user_id);
create index if not exists idx_quiz_questions_quiz_id on quiz_questions(quiz_id);

-- Migration (cho database cũ): thêm session_id, xóa user_id
alter table chat_history add column if not exists session_id uuid references sessions(id) on delete cascade;
alter table chat_history drop column if exists user_id;
-- Migration: thêm summary và state cho sessions (nếu chưa có)
alter table sessions add column if not exists summary text;
alter table sessions add column if not exists state jsonb default '{}';
