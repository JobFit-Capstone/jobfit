# Import every model so string-based relationships resolve before the mappers configure
from models.profiles import Profile
from models.resume import Resume
from models.resume_sections import ResumeSections
from models.skill import Skill
from models.resume_skill import ResumeSkill
from models.job import Company, Job, JobSource
from models.embedding import Embedding

__all__ = [
    "Company",
    "Embedding",
    "Job",
    "JobSource",
    "Profile",
    "Resume",
    "ResumeSections",
    "ResumeSkill",
    "Skill",
]
