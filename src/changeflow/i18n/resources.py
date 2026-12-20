from typing import Dict

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "ChangeFlow CCB — Work Instruction Change Control",
        "backlog": "Backlog",
        "input": "Input (Created)",
        "output": "Output (Completed)",
        "avg_cycle": "Avg Cycle Time (hrs)",
        "Draft": "Draft",
        "TechnicalReview": "Technical Review",
        "PrimaryVerification": "Primary Verification",
        "SecondaryVerification": "Secondary Verification",
        "Returned": "Returned for Rework",
        "Notification": "Stakeholder Notification",
        "Completed": "Completed",
    },
    "ko": {
        "app_title": "ChangeFlow CCB — 작업지시서 변경 관리 시스템",
        "backlog": "미완료 백로그",
        "input": "신규 접수",
        "output": "처리 완료",
        "avg_cycle": "평균 처리 시간(시간)",
        "Draft": "초안 작성",
        "TechnicalReview": "기술 문서 검토",
        "PrimaryVerification": "1차 검증",
        "SecondaryVerification": "2차 품질 검증",
        "Returned": "반려 (재작업)",
        "Notification": "배포 알림",
        "Completed": "완료",
    },
}


def translate(key: str, locale: str = "en") -> str:
    catalog = TRANSLATIONS.get(locale, TRANSLATIONS["en"])
    return catalog.get(key, key)
