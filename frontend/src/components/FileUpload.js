import React, { useState } from "react";
import axios from "axios";

export default function FileUpload() {
    const [file, setFile] = useState(null);

    const handleUpload = async(endpoint) => {
        const formData = new FormData();
        formData.append("file", file);

        const res = await axios.post(`http://localhost:8000/${endpoint}`, formData, {
            headers: { "Content-Type": "multipart/form-data" }
        });
        console.log(res.data);
    };

    return ( <
        div className = "p-4" >
        <
        input type = "file"
        onChange = { e => setFile(e.target.files[0]) }
        />  <
        button onClick = {
            () => handleUpload("upload/pdf")
        } > Upload PDF < /button>  <
        button onClick = {
            () => handleUpload("upload/excel")
        } > Upload Excel < /button>  < /
        div >
    );
}