# ForensicLens

ForensicLens is a web-based image forgery detection project designed to analyze uploaded images for possible manipulation using multiple forensic techniques. The system combines classical digital forensics methods with a lightweight web interface built using FastAPI, allowing users to upload an image and receive a structured risk assessment based on suspicious visual and metadata-based evidence.

This project was developed as a final-year project to explore how image authenticity can be assessed using practical forensic signal analysis rather than relying on a single detection method. The goal is to create a simple yet effective forensic analysis system that can detect traces of editing, re-saving, copy-move manipulation, and metadata inconsistencies.

---

## Project Overview

With the rapid growth of image editing tools and social media sharing, manipulated images are now commonly circulated online. Small changes such as object removal, region duplication, re-compression, or metadata alteration can be difficult to detect by visual inspection alone.

ForensicLens addresses this issue by applying several independent image forensic techniques and combining their outputs into a final suspicion score. The project demonstrates how multiple weak signals can be integrated into a single risk model for better decision support.

---

## Objective

The primary objective of this project is to build an image forgery detection system that can:

- detect signs of tampering in a user-uploaded image
- inspect image metadata for editing traces
- identify duplicate or copied regions within an image
- analyze noise and compression inconsistencies
- generate a final suspicion score and recommendation

This project is intended for educational, experimental, and research-oriented use rather than as a replacement for professional forensic investigation systems.

---

## Core Detection Techniques

The system uses several widely studied image forensic approaches:

- Error Level Analysis (ELA): detects compression inconsistencies that often appear after editing or re-saving
- EXIF Metadata Analysis: checks for editing software signatures, metadata loss, and suspicious timestamps
- Copy-Move Detection: identifies duplicated image regions using feature matching techniques
- Noise Analysis: detects inconsistent noise patterns associated with tampering or splicing
- DCT / Frequency Analysis: evaluates compression artifacts and frequency-domain anomalies

These techniques are combined into a final risk score using a weighted aggregation method.

---

## Why This Project Matters

Digital image forensics is an important area of research in cybersecurity, media verification, and trust analysis. The ability to identify altered images is valuable in many contexts such as journalism, forensic investigation, social media moderation, and digital evidence review.

This project provides a practical understanding of how image authenticity checks can be implemented using open-source libraries and classical image-processing methods.

---

## Technologies Used

- Python
- FastAPI
- OpenCV
- Pillow
- NumPy
- SciPy
- Jinja2
- HTML, CSS, and JavaScript

---

## Features

- Upload image files for forensic analysis
- Submit image URL for remote analysis
- Run multiple forensic checks in a single workflow
- Generate a final risk score and risk level
- Display module-wise results and recommendation messages
- Support both web interface and JSON API usage
- Easy to extend with additional forensic modules

---

## Application Workflow

1. User uploads an image or provides an image URL.
2. The application validates the file and stores it temporarily.
3. Each forensic module runs independently.
4. The output from all modules is aggregated into a final score.
5. The report is displayed to the user with suspicious indicators and recommendations.

---

## Project Structure

```text
image_forensics/
├── app.py
├── requirements.txt
├── README.md
├── forensics/
│   ├── __init__.py
│   ├── ela.py
│   ├── exif_analysis.py
│   ├── copy_move.py
│   ├── noise_analysis.py
│   ├── dct_analysis.py
│   ├── score.py
│   └── url_fetcher.py
├── static/
│   ├── css/
│   └── js/
├── templates/
│   ├── upload.html
│   └── result.html
├── uploads/
└── results/
```

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/karukuvelraj/forensiclens.git
cd forensiclens
```

### 2. Create a virtual environment

```bash
python -m venv env
```

Windows:

```bash
env\Scripts\activate
```

Linux/macOS:

```bash
source env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Application

```bash
python app.py
```

Then open the browser:

```text
http://localhost:8000
```

---

## API Endpoints

### File Upload Analysis

```http
POST /analyze
```

### URL-Based Analysis

```http
POST /analyze/url
```

### JSON API

```http
POST /api/analyze
```

The JSON response includes the final risk score, module-wise breakdown, and recommendations for the image under analysis.

---

## Risk Classification

The final score is categorized into a simple forensic risk level:

- Authentic
- Low suspicion
- Moderate suspicion
- High suspicion
- Almost certainly manipulated

This classification is based on the weighted combination of multiple analysis results, rather than a single detection signal.

---

## Research and Technical References

The following publications, datasets, and framework documentation provide the theoretical and practical background for the forensic techniques used in this project:

### Photo Forensics Foundations

- H. Farid, *Photo Forensics*, MIT Press, 2016. [Publisher page](https://mitpress.mit.edu/9780262035347/photo-forensics/)
- H. Farid, "Image forgery detection," *IEEE Signal Processing Magazine*, vol. 26, no. 2, pp. 16–25, 2009. [IEEE Xplore](https://ieeexplore.ieee.org/document/4787639)

### Error Level and Compression Analysis

- N. Krawetz, "A Picture's Worth: Digital Image Analysis," *Black Hat Briefings*, 2007. [Author's direct site mirror (PDF)](https://www.hackerfactor.com/papers/bh-dc-07-krawetz-wp.pdf)

### Copy-Move and Region Matching

- V. Christlein, C. Riess, J. Jordan, C. Riess, and E. Angelopoulou, "An evaluation of popular copy-move forgery detection approaches," *IEEE Transactions on Information Forensics and Security*, vol. 7, no. 6, pp. 1841–1854, 2012. [IEEE Xplore](https://ieeexplore.ieee.org/document/6272355)

### Noise Variance and Splicing Detection

- B. Mahdian and S. Saic, "Using noise uncertainties for image splicing detection," *Image and Vision Computing*, vol. 27, no. 10, pp. 1205–1216, 2009. [DOI](https://doi.org/10.1016/j.imavis.2009.02.001)

### Datasets and Frameworks

- [CASIA Image Tampering Detection Dataset (CASIA 2.0 Repository)](https://github.com/namtpham/casia2groundtruth)
- [FastAPI documentation](https://fastapi.tiangolo.com/)

---

## Limitations

This project is a practical academic prototype and should be interpreted as a forensic analysis support tool rather than a definitive forensic decision system. The system provides probabilistic evidence and recommendations, not legal proof.

The accuracy of the results depends on the quality of the image, type of manipulation, and the strengths of the individual detection methods used.

---

## Future Enhancements

The project can be extended in several directions:

- improved copy-move detection with stronger matching algorithms
- more detailed region highlighting for suspicious areas
- enhanced noise analysis and frequency-domain methods
- dataset-based evaluation and validation
- support for additional image formats
- integration of deep learning-based forgery detection models

---

## Acknowledgements

This project was developed as part of a final-year project focused on digital image forensics, image processing, and web application development. It uses open-source frameworks and forensic analysis techniques widely adopted in the field of computer vision and media verification.

---

## Conclusion

ForensicLens demonstrates how classical digital image forensic techniques can be integrated into a simple web application to assist in identifying possible image manipulation. The project highlights the importance of combining multiple forensic signals and provides a practical foundation for further research and development in image authenticity analysis.

---

## License

This project is intended for academic and educational purposes.

