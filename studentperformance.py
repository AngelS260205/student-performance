import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sqlite3

st.title("Student Performance Analysis")

#Load dataset
data = pd.read_excel("StudentPerformanceFactors.xlsx")
df = data.copy()

#Handle missing values
for col in df.columns:
    if df[col].isnull().sum() > 0:
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna(df[col].mode()[0])

# save cleaned data
df.to_csv("StudentPerformanceFactors.csv", index=False)

# New columns
df["Student_Efficiency"] = df["Exam_Score"] / df["Hours_Studied"].replace(0, np.nan)


def category(score):
    if score >= 80:
        return "Excellent"
    elif score >= 60:
        return "Good"
    else:
        return "Needs Improvement"


df["Performance_Category"] = df["Exam_Score"].apply(category)


#Database
def connect():
    return sqlite3.connect("student_performance.db")


conn = connect()
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS student (
    Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Hours_Studied INTEGER,
    Attendance INTEGER,
    Parental_Involvement TEXT,
    Access_to_Resources TEXT,
    Extracurricular_Activities TEXT,
    Sleep_Hours INTEGER,
    Previous_Scores INTEGER,
    Motivation_Level TEXT,
    Internet_Access TEXT,
    Tutoring_Sessions INTEGER,
    Family_Income TEXT,
    Teacher_Quality TEXT,
    School_Type TEXT,
    Peer_Influence TEXT,
    Physical_Activity INTEGER,
    Learning_Disabilities TEXT,
    Parental_Education_Level TEXT,
    Distance_from_Home TEXT,
    Gender TEXT,
    Exam_Score INTEGER
)
""")

cur.execute("SELECT COUNT(*) FROM student")
if cur.fetchone()[0] == 0:
    csv_data = pd.read_csv("StudentPerformanceFactors.csv")
    csv_data.to_sql("student", conn, if_exists="append", index=False)

conn.commit()
conn.close()

tab1, tab2, tab3, tab4 = st.tabs(["Dataset", "NumPy Analysis", "Dashboard", "Database CRUD"])

# Tab 1
with tab1:
    st.subheader("First 10 Students")
    st.dataframe(data.head(10))

    st.subheader("Dataset Information")
    st.write("Total rows:", data.shape[0])
    st.write("Total columns:", data.shape[1])

    info = pd.DataFrame({
        "Column": data.columns,
        "Data Type": data.dtypes.astype(str).values,
        "Non Null Count": data.count().values,
        "Missing Values": data.isnull().sum().values
    })
    st.dataframe(info)

    st.subheader("Statistical Summary")
    st.dataframe(data.describe())

    st.subheader("Missing Values After Handling")
    st.write("Total missing values before:", int(data.isnull().sum().sum()))
    st.write("Total missing values after:", int(df[data.columns].isnull().sum().sum()))
    st.write("Numeric columns are filled with median and text columns with mode.")

    st.subheader("New Columns")
    st.dataframe(df[["Hours_Studied", "Exam_Score", "Student_Efficiency", "Performance_Category"]].head(10))

#Tab 2 
with tab2:
    scores = np.array(df["Exam_Score"])
    hours = np.array(df["Hours_Studied"])

    st.subheader("Exam Score")
    st.write("Mean:", round(float(np.mean(scores)), 2))
    st.write("Median:", float(np.median(scores)))
    st.write("Standard Deviation:", round(float(np.std(scores)), 2))

    st.subheader("Hours Studied")
    st.write("Minimum:", int(np.min(hours)))
    st.write("Maximum:", int(np.max(hours)))

    st.subheader("Students Scoring Above 80")
    st.write("Count:", int(np.sum(scores > 80)))

#Tab 3
with tab3:
    st.sidebar.header("Dashboard Filters")

    gender = st.sidebar.multiselect("Gender", df["Gender"].unique(), default=df["Gender"].unique())
    parental = st.sidebar.multiselect("Parental Involvement", df["Parental_Involvement"].unique(),
                                      default=df["Parental_Involvement"].unique())
    resources = st.sidebar.multiselect("Access to Resources", df["Access_to_Resources"].unique(),
                                       default=df["Access_to_Resources"].unique())
    motivation = st.sidebar.multiselect("Motivation Level", df["Motivation_Level"].unique(),
                                        default=df["Motivation_Level"].unique())

    filtered = df[
        (df["Gender"].isin(gender)) &
        (df["Parental_Involvement"].isin(parental)) &
        (df["Access_to_Resources"].isin(resources)) &
        (df["Motivation_Level"].isin(motivation))
    ]

    if len(filtered) == 0:
        st.warning("No students found for the selected filters.")
    else:
        st.subheader("Overall Statistics")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Students", len(filtered))
        c2.metric("Avg Exam Score", round(filtered["Exam_Score"].mean(), 2))
        c3.metric("Avg Attendance", round(filtered["Attendance"].mean(), 2))
        c4.metric("Avg Study Hours", round(filtered["Hours_Studied"].mean(), 2))

        # bar chart
        st.subheader("Average Exam Score by Gender")
        avg_gender = filtered.groupby("Gender")["Exam_Score"].mean()
        fig, ax = plt.subplots()
        ax.bar(avg_gender.index, avg_gender.values, color=["pink", "skyblue"])
        ax.set_xlabel("Gender")
        ax.set_ylabel("Average Exam Score")
        st.pyplot(fig)

        # pie chart
        st.subheader("Students by Performance Category")
        counts = filtered["Performance_Category"].value_counts()
        fig, ax = plt.subplots()
        ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%")
        st.pyplot(fig)

        # histogram
        st.subheader("Distribution of Exam Scores")
        fig, ax = plt.subplots()
        ax.hist(filtered["Exam_Score"], bins=20, color="green", edgecolor="black")
        ax.set_xlabel("Exam Score")
        ax.set_ylabel("Number of Students")
        st.pyplot(fig)

        # scatter plot
        st.subheader("Hours Studied vs Exam Score")
        fig, ax = plt.subplots()
        ax.scatter(filtered["Hours_Studied"], filtered["Exam_Score"], alpha=0.4)
        ax.set_xlabel("Hours Studied")
        ax.set_ylabel("Exam Score")
        st.pyplot(fig)

        # summary table
        st.subheader("Average Exam Score by Parental Involvement")
        summary = filtered.groupby("Parental_Involvement")["Exam_Score"].mean().round(2).reset_index()
        summary.columns = ["Parental Involvement", "Average Exam Score"]
        st.table(summary)

#Tab 4
with tab4:
    st.subheader("Student Database")
    option = st.radio("Select Operation", ["Create", "Read", "Update", "Delete"], horizontal=True)
    columns = list(data.columns)

    # CREATE
    if option == "Create":
        with st.form("add_form"):
            values = []
            for col in columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    value = st.number_input(col, min_value=0, value=int(df[col].median()))
                else:
                    value = st.selectbox(col, df[col].unique())
                values.append(value)
            submit = st.form_submit_button("Add Student")

        if submit:
            conn = connect()
            cur = conn.cursor()
            names = ", ".join(columns)
            marks = ", ".join(["?"] * len(columns))
            cur.execute(f"INSERT INTO student ({names}) VALUES ({marks})", values)
            conn.commit()
            st.success(f"Student added with ID {cur.lastrowid}")
            conn.close()

    # READ
    elif option == "Read":
        search_id = st.number_input("Enter Student ID (0 to show all)", min_value=0, value=0)
        conn = connect()
        if search_id == 0:
            result = pd.read_sql("SELECT * FROM student", conn)
        else:
            result = pd.read_sql("SELECT * FROM student WHERE Student_ID = ?", conn, params=(search_id,))
        conn.close()

        if len(result) == 0:
            st.warning("Student not found")
        else:
            st.write("Records found:", len(result))
            st.dataframe(result)

    # UPDATE
    elif option == "Update":
        student_id = st.number_input("Enter Student ID to update", min_value=1, value=1)
        conn = connect()
        result = pd.read_sql("SELECT * FROM student WHERE Student_ID = ?", conn, params=(student_id,))
        conn.close()

        if len(result) == 0:
            st.warning("Student not found")
        else:
            with st.form("update_form"):
                values = []
                for col in columns:
                    old = result[col][0]
                    key = f"{col}_{student_id}"
                    if pd.api.types.is_numeric_dtype(df[col]):
                        value = st.number_input(col, min_value=0, value=int(old), key=key)
                    else:
                        choices = list(df[col].unique())
                        value = st.selectbox(col, choices, index=choices.index(old), key=key)
                    values.append(value)
                submit = st.form_submit_button("Update Student")

            if submit:
                conn = connect()
                set_part = ", ".join([col + " = ?" for col in columns])
                conn.execute(f"UPDATE student SET {set_part} WHERE Student_ID = ?", values + [student_id])
                conn.commit()
                conn.close()
                st.success("Student updated successfully")

    # DELETE
    elif option == "Delete":
        student_id = st.number_input("Enter Student ID to delete", min_value=1, value=1)
        if st.button("Delete Student"):
            conn = connect()
            cur = conn.cursor()
            cur.execute("DELETE FROM student WHERE Student_ID = ?", (student_id,))
            conn.commit()
            if cur.rowcount > 0:
                st.success("Student deleted successfully")
            else:
                st.warning("Student not found")
            conn.close()
