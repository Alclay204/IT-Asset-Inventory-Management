# IT-Asset-Inventory-Management
![Status](https://img.shields.io/badge/Portfolio-In%20Progress-blue)
![Projects](https://img.shields.io/badge/Projects-1-gold)
![Focus](https://img.shields.io/badge/Focus-Cybersecurity-green)

# GROUP C / DAY 2
# IT Asset and Inventory Management System
## Stakeholder story and team formation
### Stakeholder story | Dr. Ahmed

I manage the IT department of a medium-sized organization. We have hundreds of laptops, desktops, monitors, mobile devices, and networking equipment.

Currently, we maintain our inventory using spreadsheets. Different employees update these spreadsheets, and the information is not always accurate.

Sometimes, we cannot determine which employee has been assigned a particular laptop or whether a device has been returned. We also have difficulty identifying equipment that needs replacement or maintenance.

I would like a centralized system that helps my department maintain accurate records of our IT assets and their current status.

I am concerned that unauthorized employees may modify or delete important inventory records. I need a solution that improves accountability, reduces manual work, and helps management make better purchasing decisions.

## Team members and responsibilities
| Role | Student name | Responsibility today |
|--|--|--|
| Project Manager |	Almetric Clay |	Lead interview; document requirements; plan and assign work. |
| Developer |	Arther Fuller |	Identify features, user workflows, and technical feasibility. |
| Security Engineer |	Yarelis Cortes | Identify sensitive data, risks, and security needs. |
|Deployment Engineer |	Ankush Vinayak |	Identify hosting, environment, availability, and support needs. |

Today: Form your team, interview the stakeholder, document requirements, and confirm scope before creating Agile work items. Do not begin coding. Use fictional data only.


# Stakeholder interview worksheet

Each team member must ask questions. Record the stakeholder’s answers below. Use the prompts to guide discussion and ask follow-up questions where needed.

## Project Manager
Which inventory problems should be resolved first?
Inaccurate records and tracking assigned equipment

## Developer
What asset information and changes must the system support?
Asset ID, device type, serial number, employee, and status

## Security Engineer
Who may view, update, or delete asset records?
Authorized employees and management may view asset records. IT staff may add and update records, while only administrators may delete records. Access should be based on each user’s role and job responsibilities to prevent unauthorized changes.

## Deployment Engineer
Where will the inventory system be hosted and used?
Either a virtual machine or a local machine

## Additional questions / stakeholder responses

# Business and functional requirements
## Business problem and objective
### What problem is the stakeholder trying to solve?

The stakeholder currently uses spreadsheets to manage IT assets, resulting in an inaccurate inventory records, difficulty tracking assigned equipment, and unauthorized changes. The objective is to create a centralized and secure system that improves inventory accuracy, accountability, and efficiency.

### What measurable or observable outcomes would indicate success?

Tracking IT assets, demonstrate equipment assignments and returns, and preventing unauthorized record modifications

### Target users and their roles

Administrators, IT staff, and management

## Functional requirements
List what the system must do. Mark priority as Must, Should or Could. Write an observable acceptance criterion for each requirement.
| ID |	Functional requirement |	Priority	Acceptance criterion |
|--|--|--|
| FR-01 |	Allow authorized users to add, view, and update asset records |	Must	IT staff can successfully create and update inventory records. |
| FR-02 |	Track equipment assignments and returns |	Must	Users can identify who has been assigned equipment and whether it has been returned. |
| FR-03 |	Track asset status and maintenance needs |	Must	Users can identify available, assigned, damaged, and retired equipment. |
| FR-04 |	Provide role-based access control |	Must	Users can only perform actions permitted by their assigned roles. |
| FR-05 |	Maintain a history of inventory changes |	Must	The system records who modifies a record, when, and what was changed. |
| FR-06 |	Generate inventory reports |	Should	Management can generate reports showing asset status and replacement needs. |


# Non-functional, security and deployment requirements
## Non-functional requirements
How well must the system operate? Consider usability, performance, and reliability.
| ID |	Requirement |	Acceptance / verification |
|--|--|--|
| NFR-01 |	Easy-to-use interface |	Users can local and update assets without assistance |
| NFR-02 |	Reliable performance |	Inventory searches complete within three seconds during testing |

### Security requirements
How must information, accounts, and system access be protected?
| ID |	Requirement |	Acceptance / verification |
|--|--|--|
| SR-01 |	The system must implement role-based access control to prevent unauthorized access, modification, and deletion of asset records |	Verify that users can only perform actions permitted by their assigned roles |
| SR-02 | The system must maintain audit logs of asset creation, modification, and deletion |	Verify that each action records the username, date, time, and action performed |

### Deployment requirements
Where and how must the application be hosted, accessed, and maintained?
| ID |	Requirement |	Acceptance / verification |
|--|--|--|
| DR-01 |	The system will be hosted on either a virtual machine or a local machine. Authorized users will reach it through a web browser on the organizations internal network | 	The application opens in a browser form ab authorized computer on the network. Users outside the network or without authorization can’t reach it |
| DR-02 |	The host machine must have a documented setup (operating system, software versions, and configuration). IT staff will maintain it, including updates, Security patches, and regular backups of data |	The setup steps are written down. A backup is created and successfully restored in a test. An IT contact is listed for support |

### Constraints, risks and open questions




Stakeholder approval:       ☐ Approved       ☐ Revise and resubmit


Stakeholder signature: __________________________    Date: ____________
