import { useState } from "react";

const KEY = "studentId";

// Simple stand-in for login: the student ID lives in localStorage.
// localStorage can throw (private mode, blocked storage), so every access is wrapped.
export default function useStudentId() {
  const [studentId, setStudentIdState] = useState(() => {
    try {
      return localStorage.getItem(KEY) || "";
    } catch {
      return "";
    }
  });

  function setStudentId(value) {
    setStudentIdState(value);
    try {
      localStorage.setItem(KEY, value);
    } catch {
      /* ignore: the ID just won't be remembered */
    }
  }

  return [studentId, setStudentId];
}
