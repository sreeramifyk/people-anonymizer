# Privacy & Ethics Guidelines

## Overview

The People Anonymizer + Zone Intrusion Alert System is designed with **privacy-first principles**. This document outlines the privacy measures, ethical considerations, and responsible use guidelines.

## Core Privacy Principles

### 1. On-Device Processing
- ✅ **All video processing happens locally** on your device
- ✅ **No data is sent to external servers** (except optional email alerts)
- ✅ Inference runs on CPU without requiring cloud services
- ✅ Full control over your data

### 2. No Face Storage
- ✅ **Face images are NEVER stored** to disk
- ✅ Only detection coordinates (bounding boxes) are logged
- ✅ Anonymization is applied **before** any storage or transmission
- ✅ Face detection is used solely for anonymization purposes

### 3. Anonymization by Default
- ✅ **Anonymization is enabled by default**
- ✅ Multiple anonymization modes: blur, pixelate, silhouette
- ✅ Cannot disable anonymization without explicit user action
- ✅ All snapshots and logs contain only anonymized images

### 4. Configurable Data Retention
- ✅ **Default retention: 7 days**
- ✅ Automatic cleanup of old event logs
- ✅ User-configurable retention period
- ✅ Option to disable all logging

### 5. Transparency & Consent
- ✅ **Clear visual indicators** when monitoring is active
- ✅ Must obtain consent before deploying in shared spaces
- ✅ Provide notice to individuals being monitored
- ✅ Document your monitoring policies

## Privacy Configuration

### Recommended Settings for Maximum Privacy

```python
# In src/backend/config.py

# Do NOT store face images
STORE_FACE_IMAGES = False

# Store only anonymized snapshots
STORE_FRAME_SNAPSHOTS = True
ANONYMIZE_BEFORE_STORAGE = True

# Shorter retention period
EVENT_RETENTION_DAYS = 3

# Disable unnecessary logging
LOG_DETECTIONS = False  # If you don't need event logs

# Use strongest anonymization
ANONYMIZATION_MODE = "silhouette"  # Most privacy-preserving
```

### Data Minimization

Only collect what you need:

- **Detection logs**: Timestamp, number of persons, zone alerts
- **DO NOT log**: Faces, identifiable features, unnecessary metadata
- **Snapshots**: Only anonymized frames, only if needed for security review

## Ethical Use Guidelines

### ✅ Appropriate Uses

1. **Home Security**
   - Monitor your own property
   - Protect family and possessions
   - Receive alerts when you're away

2. **Workplace Safety**
   - Monitor restricted areas (with employee consent)
   - Track occupancy for safety compliance
   - Alert for unauthorized access to hazardous zones

3. **Retail Analytics (Anonymized)**
   - Count customers (anonymized)
   - Analyze traffic patterns
   - Optimize store layout

4. **Research & Development**
   - Test computer vision algorithms
   - Develop privacy-preserving technologies
   - Academic research with consent

### ❌ Inappropriate Uses

1. **Covert Surveillance**
   - ❌ Hidden cameras without consent
   - ❌ Tracking individuals without authorization
   - ❌ Monitoring without clear notice

2. **Identification & Tracking**
   - ❌ Facial recognition or identification
   - ❌ Cross-location tracking
   - ❌ Building identity profiles

3. **Discrimination**
   - ❌ Biased monitoring of specific groups
   - ❌ Discriminatory alert policies
   - ❌ Using data for unfair treatment

4. **Privacy Violations**
   - ❌ Monitoring private spaces (bathrooms, changing rooms)
   - ❌ Sharing identifiable footage without consent
   - ❌ Violating local privacy laws

## Legal Compliance

### GDPR (European Union)

If deploying in the EU:

1. **Legal Basis**: Establish lawful basis for processing
   - Legitimate interest (security)
   - Consent (for non-essential monitoring)
   - Legal obligation (safety compliance)

2. **Transparency**: Provide clear notice
   - Who is monitoring
   - Why data is collected
   - How long it's retained
   - Contact information

3. **Data Subject Rights**: Honor requests
   - Right to access
   - Right to erasure
   - Right to object
   - Right to data portability

4. **Data Protection Impact Assessment (DPIA)**
   - Required for high-risk processing
   - Document privacy risks and mitigation
   - Consult with Data Protection Officer (DPO)

### CCPA (California, USA)

If deploying in California:

1. **Notice**: Inform users about data collection
2. **Opt-Out**: Provide option to opt out of monitoring
3. **Data Access**: Allow users to request their data
4. **Data Deletion**: Honor deletion requests
5. **No Sale**: Do not sell personal information

### Other Jurisdictions

- **Canada (PIPEDA)**: Consent, accountability, transparency
- **Australia (Privacy Act)**: Collection limitation, security
- **UK (Data Protection Act)**: Similar to GDPR
- **Check your local laws**: Privacy requirements vary by location

## Implementation Recommendations

### 1. Notice & Signage

**Post clear signs:**
```
⚠️ VIDEO MONITORING IN USE

This area is monitored for security purposes.
Images are processed locally and anonymized.
No facial recognition is used.
Data is retained for 7 days.

For questions: security@example.com
```

### 2. Consent Management

For workplaces or shared spaces:

- Obtain written consent from employees/residents
- Document consent records
- Allow individuals to opt out (where feasible)
- Review consent annually

### 3. Access Controls

- **Limit access** to monitoring system
- **Strong passwords** and authentication
- **Audit logs** for system access
- **Regular security reviews**

### 4. Data Handling

- **Minimize collection**: Only what's necessary
- **Secure storage**: Encrypt sensitive data
- **Secure transmission**: Use HTTPS/TLS for alerts
- **Secure deletion**: Overwrite deleted data

### 5. Regular Audits

- Review logs quarterly
- Check for privacy compliance
- Update policies as needed
- Train users on privacy practices

## Privacy-Enhancing Features

### Built-in Protections

1. **Anonymous Person Detection**
   - Detects "persons" not "identities"
   - No biometric data collection
   - No feature extraction for identification

2. **Temporal Limits**
   - Zone intrusion requires minimum time threshold
   - Alert cooldown prevents over-monitoring
   - Configurable monitoring schedules

3. **Data Separation**
   - Detection data stored separately from images
   - No linkage between events and identities
   - Anonymized snapshots only

### Optional Enhancements

1. **Differential Privacy**
   - Add noise to aggregate statistics
   - Prevent individual re-identification

2. **Edge Processing Only**
   - Disable all network features
   - Run completely offline
   - No external dependencies

3. **Automatic Redaction**
   - Blur entire persons (not just faces)
   - Redact identifying objects (license plates, signs)

## Incident Response

### If Privacy Breach Occurs

1. **Contain**: Stop the breach immediately
2. **Assess**: Determine scope and impact
3. **Notify**: Inform affected individuals (if identifiable)
4. **Report**: Notify authorities if required by law
5. **Remediate**: Fix vulnerabilities
6. **Review**: Update policies and procedures

### Breach Prevention

- Regular security updates
- Access controls and monitoring
- Encrypted storage
- Incident response plan

## Resources

### Privacy Regulations

- **GDPR**: https://gdpr.eu/
- **CCPA**: https://oag.ca.gov/privacy/ccpa
- **PIPEDA**: https://www.priv.gc.ca/en/privacy-topics/privacy-laws-in-canada/the-personal-information-protection-and-electronic-documents-act-pipeda/

### Best Practices

- **NIST Privacy Framework**: https://www.nist.gov/privacy-framework
- **ICO Guidelines (UK)**: https://ico.org.uk/for-organisations/cctv/
- **EFF Surveillance Guidelines**: https://www.eff.org/

## Contact & Questions

For privacy-related questions or concerns:

- Review documentation: [docs/](.)
- Report issues: GitHub Issues
- Contact: [Your contact information]

---

**Last Updated**: 2025-01-27

**Remember**: With great surveillance power comes great responsibility. Always prioritize privacy and use this system ethically.
