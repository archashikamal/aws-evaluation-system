"""Add the sample question to the database. Safe to run more than once.

Usage (from backend/):  python seed.py
"""
from app import models
from app.database import Base, SessionLocal, engine

QUESTION = "Explain the AWS Shared Responsibility Model and give one example of what AWS and the customer are each responsible for."

# (concept, weight): the key ideas a good answer should contain
CONCEPTS = [
    ("AWS is responsible for security OF the cloud: the physical data centers, hardware, networking and the host/virtualization layer", 3),
    ("The customer is responsible for security IN the cloud: their data, identity and access management (IAM), and configuration", 3),
    ("Responsibility shifts with the service type: more is managed by AWS for managed services than for EC2/IaaS", 2),
    ("A correct example for each side, e.g. AWS secures data centers; the customer patches the guest OS or configures security groups and encryption", 2),
]

REFERENCE_ANSWER = (
    "The Shared Responsibility Model splits security duties between AWS and the customer. AWS is responsible for "
    "security of the cloud: the facilities, hardware, global network and virtualization layer. The customer is "
    "responsible for security in the cloud: their data, IAM, operating system patching on EC2, security groups, "
    "and encryption choices. The split varies by service; for managed services such as RDS or S3 AWS handles more. "
    "Example: AWS protects the physical data center, while the customer must patch the guest OS on an EC2 instance."
)


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Question).filter(models.Question.text == QUESTION).first():
            print("Sample question already exists.")
            return
        q = models.Question(text=QUESTION, max_marks=10)
        q.concepts = [models.ReferenceConcept(concept_text=t, weight=w) for t, w in CONCEPTS]
        q.reference_answers = [models.ReferenceAnswer(answer_text=REFERENCE_ANSWER)]
        db.add(q)
        db.commit()
        print(f"Added question #{q.id}.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
