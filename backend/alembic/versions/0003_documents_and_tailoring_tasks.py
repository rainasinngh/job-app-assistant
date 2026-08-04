"""add document metadata and persistent tailoring tasks

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE jobsource ADD VALUE IF NOT EXISTS 'remotive'")
    op.execute("ALTER TYPE jobsource ADD VALUE IF NOT EXISTS 'arbeitnow'")
    op.add_column("users", sa.Column("base_resume_pdf_path", sa.String(500), nullable=True))
    op.add_column("users", sa.Column("base_resume_filename", sa.String(255), nullable=True))
    op.add_column("jobs", sa.Column("work_mode", sa.String(50), nullable=True))
    op.add_column("jobs", sa.Column("job_type", sa.String(50), nullable=True))
    op.add_column("jobs", sa.Column("experience_level", sa.String(50), nullable=True))
    op.add_column("resumes", sa.Column("pdf_path", sa.String(500), nullable=True))
    op.add_column("resumes", sa.Column("ai_version", sa.String(100), nullable=True))
    op.add_column("applications", sa.Column("cover_letter_pdf_path", sa.String(500), nullable=True))
    op.add_column("applications", sa.Column("ai_version", sa.String(100), nullable=True))
    op.create_table(
        "tailoring_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id"), nullable=True),
        sa.Column("workflow", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("progress_step", sa.String(100), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("job_title", sa.String(500), nullable=False), sa.Column("company", sa.String(255), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=False), sa.Column("apply_url", sa.String(1000), nullable=False),
        sa.Column("original_resume_text", sa.Text(), nullable=False), sa.Column("tailored_resume_text", sa.Text(), nullable=True),
        sa.Column("cover_letter_text", sa.Text(), nullable=True), sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("skills_order", sa.Text(), nullable=True), sa.Column("ats_score", sa.Float(), nullable=True),
        sa.Column("keyword_score", sa.Float(), nullable=True), sa.Column("ai_version", sa.String(100), nullable=True),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resumes.id"), nullable=True),
        sa.Column("resume_pdf_path", sa.String(500), nullable=True), sa.Column("cover_letter_pdf_path", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("completed_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("tailoring_tasks")
    for table, column in [("applications", "ai_version"), ("applications", "cover_letter_pdf_path"), ("resumes", "ai_version"), ("resumes", "pdf_path"), ("jobs", "experience_level"), ("jobs", "job_type"), ("jobs", "work_mode"), ("users", "base_resume_filename"), ("users", "base_resume_pdf_path")]:
        op.drop_column(table, column)
